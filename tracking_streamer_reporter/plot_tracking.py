import os
os.environ['LIBGL_ALWAYS_SOFTWARE'] = '1'
os.environ['MESA_GL_VERSION_OVERRIDE'] = '3.3' 
os.environ['MESA_GLSL_VERSION_OVERRIDE'] = '330'

from avp_stream import VisionProStreamer
import open3d as o3d
import numpy as np
from open3d_visualizer import Open3DVisualizer
import time

# from ros_matrix_publisher import RosMatrixPublisher

# avp_ip = "10.1.131.204" 
avp_ip = "192.168.68.61"
point_count=53
s = VisionProStreamer(ip = avp_ip, record = True)
# pub = RosMatrixPublisher(node_name='avp_matrix_publisher')
# pub.start()
# print("ROS publisher started. Publishing avp/<key> topics when new frames arrive.")
pairs = [[0,1]]
# pairs = [[0,1], [1,2],[2,3],[3,4],[4,5],[5,6],[1,7],[7,8],[8,9],[9,10],[10,11]]

visualizer = Open3DVisualizer(point_count=point_count, pairs=pairs)  # 1 head + 1 wrist + 25 finger joints
visualizer.vis_start()
last_ref = None
try:
    while True:
        start_time = time.time()
        r = s.latest
        # inspect container
        if r is not None and r is not last_ref:
            # pub.publish(r)
            last_ref = r
        # time.sleep(0.005)
        pointslist = np.zeros((point_count,4,4))
        pointslist[0] = np.array(r['head'][0])
        pointslist[1] = np.array(r['left_wrist'][0])
        pointslist[2] = np.array(r['right_wrist'][0])
        for i in range(25):
            pointslist[i+3] = np.array(r['left_wrist'][0] @ r['left_fingers'][i])
            pointslist[i+3+25] = np.array(r['right_wrist'][0] @ r['right_fingers'][i])
        # print(pointslist)
        # print(pointslist.shape)
        visualizer.pointlist_update(pointslist)
        end_time = time.time()
        print(f"Frame fetched and processed in {end_time - start_time:.4f} seconds.")
        


except KeyboardInterrupt:
    # pub.stop()
    visualizer.vis_stop()
    print("Stopped by user")