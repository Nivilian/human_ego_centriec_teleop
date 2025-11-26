import threading
from typing import Any, Dict

import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray, MultiArrayDimension, Float32


class _MatrixPublisherNode(Node):
    """Internal rclpy Node: creates publishers dynamically per key."""

    def __init__(self, node_name: str = 'matrix_publisher'):
        super().__init__(node_name)
        # avoid clashing with any attributes on rclpy.Node
        # rclpy.Node uses an internal attribute named `_publishers` (a list),
        # so use a distinct name for our map to avoid overwriting it.
        self._avp_publishers = {}  # key -> (type, publisher)

    def ensure_publisher(self, key: str, value: Any):
        """Create a publisher for key if it doesn't exist.

        Matrices (np.ndarray) -> Float32MultiArray
        Scalars (float/int) -> Float32
        Topic name: "avp/<key>"
        """
        if key in self._avp_publishers:
            return

        topic = f'avp/{key}'
        if isinstance(value, (np.ndarray,)):
            pub = self.create_publisher(Float32MultiArray, topic, 10)
            self._avp_publishers[key] = ("matrix", pub)
            self.get_logger().info(f"Created matrix publisher for topic: {topic}")
        elif isinstance(value, (float, int)):
            pub = self.create_publisher(Float32, topic, 10)
            self._avp_publishers[key] = ("float", pub)
            self.get_logger().info(f"Created float publisher for topic: {topic}")
        else:
            # fallback: try to convert to numpy array -> matrix publisher
            try:
                np.asarray(value)
                pub = self.create_publisher(Float32MultiArray, topic, 10)
                self._avp_publishers[key] = ("matrix", pub)
                self.get_logger().info(f"Created matrix publisher (fallback) for topic: {topic}")
            except Exception:
                self.get_logger().warning(f"Unsupported value type for key '{key}': {type(value)}")

    def publish_key(self, key: str, value: Any):
        kind, pub = self._avp_publishers[key]
        if kind == "matrix":
            msg = Float32MultiArray()
            arr = np.asarray(value, dtype=np.float32)
            # fill layout dims from shape
            msg.layout.dim = []
            # create MultiArrayDimension entries for each axis
            stride = int(arr.size)
            for i, s in enumerate(arr.shape):
                dim = MultiArrayDimension()
                dim.label = f"dim_{i}"
                dim.size = int(s)
                dim.stride = stride
                msg.layout.dim.append(dim)
                stride = int(stride // s) if s != 0 else 0
            msg.data = arr.ravel().astype(np.float32).tolist()
            pub.publish(msg)
        else:
            msg = Float32()
            msg.data = float(value)
            pub.publish(msg)


class RosMatrixPublisher:
    """Public wrapper: manages rclpy init, background spin thread and exposes publish(r).

    Usage:
        p = RosMatrixPublisher()
        p.start()
        p.publish(r)
        p.stop()

    The wrapper will create one topic per key with name `avp/<key>`.
    Matrices are published as std_msgs/Float32MultiArray with layout.dim populated.
    Scalars are published as std_msgs/Float32.
    """

    def __init__(self, node_name: str = 'matrix_publisher'):
        self.node_name = node_name
        self.node = None
        self._spin_thread = None
        self._started = False

    def start(self):
        if self._started:
            return
        # initialize rclpy (safe to call once per process)
        rclpy.init(args=None)
        self.node = _MatrixPublisherNode(self.node_name)
        # start background spinner thread
        self._spin_thread = threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True)
        self._spin_thread.start()
        self._started = True

    def publish(self, r: Dict[str, Any]):
        """Publish all keys found in dict r. Creates publishers on the fly.

        This method is thread-safe w.r.t. the background spinner because rclpy
        publisher.publish can be called from any thread as long as the node exists.
        """
        if not self._started:
            raise RuntimeError("RosMatrixPublisher not started. Call start() before publish().")

        # ensure publishers exist for keys
        for k, v in r.items():
            # skip None
            if v is None:
                continue
            self.node.ensure_publisher(k, v)

        # publish values
        for k, v in r.items():
            if v is None or k not in self.node._avp_publishers:
                continue
            try:
                self.node.publish_key(k, v)
            except Exception as e:
                self.node.get_logger().error(f"Failed to publish key {k}: {e}")

    def stop(self):
        if not self._started:
            return
        try:
            # request node shutdown
            if self.node is not None:
                # destroy node first
                self.node.destroy_node()
                self.node = None
            # shutdown rclpy
            rclpy.shutdown()
        finally:
            self._started = False
            if self._spin_thread is not None and self._spin_thread.is_alive():
                self._spin_thread.join(timeout=1.0)
            self._spin_thread = None


__all__ = ["RosMatrixPublisher"]
