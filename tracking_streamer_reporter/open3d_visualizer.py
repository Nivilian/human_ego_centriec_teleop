import open3d as o3d
import numpy as np
import time
import threading
import copy
import os
from IPython import embed

class Open3DVisualizer:
    def __init__(self, point_count, point_size=0.01, coordinate_size=0.05, pairs=None, show_axes=False, optimize_performance=True):
        """
        Initialize Open3D visualizer for multiple points
        
        Args:
            point_count: Number of points (N)
            point_size: Size of point spheres
            coordinate_size: Size of coordinate frames
            show_axes: Whether to show coordinate axes for each point
            optimize_performance: Enable performance optimizations
        """
        self.point_count = point_count
        self.point_size = point_size
        self.coordinate_size = coordinate_size
        self.show_axes = show_axes
        self.optimize_performance = optimize_performance
        
        self.coordinate_frames = []
        self.point_spheres = []
        self.vector_arrows = []
        self._frame_templates = []
        self._sphere_templates = []
        
        self.colors = []
        self.last_transforms = [np.eye(4, dtype=float) for _ in range(point_count)]
        self.last_positions = [np.zeros(3, dtype=float) for _ in range(point_count)]
        
        self.vis = None
        self.is_running = False

        self._orig_sphere = None
        self._orig_axes = None
        self._demo_link_pairs = None
        self._demo_link_lines = None
        self._persistent_links = False
        
        if pairs is not None:
            self.set_demo_links(pairs)
        else:
            self._persistent_links = False

        self._initialize_objects()
    
    def _initialize_objects(self):
        """Initialize coordinate frames, spheres, and arrows for all points"""
        colors = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 1.0, 0.0],
            [1.0, 0.0, 1.0],
            [0.0, 1.0, 1.0],
        ]
        
        for i in range(self.point_count):
            if self.show_axes:
                frame_tpl = o3d.geometry.TriangleMesh.create_coordinate_frame(
                    size=self.coordinate_size
                )
                frame_color = np.array(colors[i % len(colors)], dtype=float)
                frame_tpl.paint_uniform_color(frame_color)
                self._frame_templates.append(frame_tpl)
                frame = copy.deepcopy(frame_tpl)
                self.coordinate_frames.append(frame)
            else:
                self._frame_templates.append(None)
                self.coordinate_frames.append(None)
            
            self.colors.append(colors[i % len(colors)])
            
            sphere_tpl = o3d.geometry.TriangleMesh.create_sphere(radius=self.point_size)
            sphere_tpl.paint_uniform_color(colors[i % len(colors)])
            self._sphere_templates.append(sphere_tpl)
            sphere = copy.deepcopy(sphere_tpl)
            self.point_spheres.append(sphere)
            
            arrow = o3d.geometry.TriangleMesh.create_arrow(
                cylinder_radius=0.005 * 0.1,
                cone_radius=0.01 * 0.1,
                cylinder_height=0.01 * 0.1,
                cone_height=0.02 * 0.1
            )
            arrow.paint_uniform_color(colors[i % len(colors)])
            arrow.translate([0, 0, -10])
            self.vector_arrows.append(arrow)
    
    def _create_vector_arrow(self, start_point, direction_vector, color):
        """Create an arrow from start point in direction vector"""
        vector_length = np.linalg.norm(direction_vector)
        
        if vector_length < 1e-6:
            arrow = o3d.geometry.TriangleMesh.create_arrow(
                cylinder_radius=0.005 * 0.1,
                cone_radius=0.01 * 0.1,
                cylinder_height=0.01 * 0.1,
                cone_height=0.02 * 0.1
            )
            arrow.paint_uniform_color(color)
            arrow.translate([0, 0, -10])
            return arrow
        
        arrow = o3d.geometry.TriangleMesh.create_arrow(
            cylinder_radius=0.005 * 0.1,
            cone_radius=0.01 * 0.1,
            cylinder_height=vector_length * 0.8 * 0.1,
            cone_height=vector_length * 0.2 * 0.1
        )
        
        z_axis = np.array([0.0, 0.0, 1.0], dtype=float)
        direction_norm = np.asarray(direction_vector, dtype=float) / vector_length
        
        if not np.allclose(z_axis, direction_norm) and not np.allclose(z_axis, -direction_norm):
            rotation_axis = np.cross(z_axis, direction_norm)
            rotation_axis = rotation_axis / np.linalg.norm(rotation_axis)
            rotation_angle = np.arccos(np.clip(np.dot(z_axis, direction_norm), -1.0, 1.0))
            R = o3d.geometry.get_rotation_matrix_from_axis_angle(rotation_axis * rotation_angle)
            arrow.rotate(R, center=(0,0,0))
        elif np.allclose(z_axis, -direction_norm):
            R = o3d.geometry.get_rotation_matrix_from_axis_angle(np.array([1.0,0.0,0.0]) * np.pi)
            arrow.rotate(R, center=(0,0,0))
        
        arrow.paint_uniform_color(color)
        arrow.translate(start_point)
        return arrow
    
    def _update_vector_arrow(self, point_index, position, transform_matrix):
        """Optimized arrow update by reusing existing geometry"""
        rot = np.asarray(transform_matrix[:3, :3], dtype=float)
        dir_vec = rot[:, 2] * self.coordinate_size
        color = self.colors[point_index]
        
        arrow = self.vector_arrows[point_index]
        
        arrow.translate(-arrow.get_center())
        
        vector_length = np.linalg.norm(dir_vec)
        if vector_length > 1e-6:
            scale_matrix = np.eye(4)
            scale_matrix[:3, :3] *= vector_length * 0.1
            arrow.transform(scale_matrix)
            
            z_axis = np.array([0.0, 0.0, 1.0], dtype=float)
            direction_norm = dir_vec / vector_length
            
            if not np.allclose(z_axis, direction_norm) and not np.allclose(z_axis, -direction_norm):
                rotation_axis = np.cross(z_axis, direction_norm)
                rotation_axis = rotation_axis / np.linalg.norm(rotation_axis)
                rotation_angle = np.arccos(np.clip(np.dot(z_axis, direction_norm), -1.0, 1.0))
                R = o3d.geometry.get_rotation_matrix_from_axis_angle(rotation_axis * rotation_angle)
                arrow.rotate(R, center=(0,0,0))
            elif np.allclose(z_axis, -direction_norm):
                R = o3d.geometry.get_rotation_matrix_from_axis_angle(np.array([1.0,0.0,0.0]) * np.pi)
                arrow.rotate(R, center=(0,0,0))
        
        arrow.translate(position)
        
        if self.vis:
            self.vis.update_geometry(arrow)
    
    def _visualization_loop(self):
        """Main visualization loop running in separate thread"""
        while self.is_running:
            if self.vis:
                try:
                    self.vis.poll_events()
                    self.vis.update_renderer()
                except RuntimeError as e:
                    print(f"Visualizer thread caught RuntimeError: {e}")
                    self.is_running = False
                    break
                except Exception as e:
                    print(f"Visualizer thread caught unexpected exception: {e}")
                    self.is_running = False
                    break
    
    def vis_start(self):
        """Activate the visualizer window"""
        if self.is_running:
            print("Visualizer is already running")
            return
        self.vis = o3d.visualization.Visualizer()
        self.vis.create_window(window_name="Multi-Point Visualizer", width=1200, height=800)
        
        for i, frame in enumerate(self.coordinate_frames):
            if frame is not None:
                self.vis.add_geometry(frame)
        for sphere in self.point_spheres:
            self.vis.add_geometry(sphere)
        for arrow in self.vector_arrows:
            self.vis.add_geometry(arrow)
        
        if self._orig_sphere is not None:
            try:
                self.vis.add_geometry(self._orig_sphere)
            except Exception:
                pass
        if self._orig_axes is not None:
            try:
                self.vis.add_geometry(self._orig_axes)
            except Exception:
                pass

        self.is_running = True
        print(f"Visualizer started with {self.point_count} points")
        self.demonstrate_original_point()
    
    def vis_stop(self):
        """Deactivate the visualizer window"""
        if not self.is_running:
            print("Visualizer stopping")
            return
        
        self.is_running = False
        
        if self.vis:
            self.vis.destroy_window()
            self.vis = None
        
        print("Visualizer stopped")
    
    def point_vis(self, point_index, transform_matrix):
        """Update visualization for one point"""
        if point_index >= self.point_count:
            raise ValueError(f"Point index {point_index} exceeds maximum {self.point_count-1}")

        if transform_matrix.shape != (4, 4):
            raise ValueError("Transform matrix must be 4x4")

        position = transform_matrix[:3, 3].astype(float)

        if self.optimize_performance:
            if self.coordinate_frames[point_index] is not None:
                self.coordinate_frames[point_index].transform(np.eye(4))
                self.coordinate_frames[point_index].transform(transform_matrix)
            
            self.point_spheres[point_index].translate(-self.point_spheres[point_index].get_center())
            self.point_spheres[point_index].translate(position)
        else:
            if self.coordinate_frames[point_index] is not None:
                prev_T = self.last_transforms[point_index]
                delta = transform_matrix @ np.linalg.inv(prev_T)
                self.coordinate_frames[point_index].transform(delta)
            
            prev_pos = self.last_positions[point_index]
            delta_pos = position - prev_pos
            self.point_spheres[point_index].translate(delta_pos)
        
        self.last_transforms[point_index] = transform_matrix.copy()
        self.last_positions[point_index] = position.copy()

        if self.optimize_performance:
            self._update_vector_arrow(point_index, position, transform_matrix)
        else:
            try:
                old_arrow = self.vector_arrows[point_index]
                if self.vis:
                    try:
                        self.vis.remove_geometry(old_arrow, reset_bounding_box=False)
                    except Exception:
                        pass
            except Exception:
                pass

            rot = np.asarray(transform_matrix[:3, :3], dtype=float)
            dir_vec = rot[:, 2] * self.coordinate_size
            color = self.colors[point_index]
            new_arrow = self._create_vector_arrow(position, dir_vec, color)
            self.vector_arrows[point_index] = new_arrow
            if self.vis:
                self.vis.add_geometry(new_arrow, reset_bounding_box=False)
    
    def points_vis(self, transform_matrices):
        """Update visualization for all points"""
        if len(transform_matrices) != self.point_count:
            raise ValueError(f"Expected {self.point_count} matrices, got {len(transform_matrices)}")
        
        for i in range(self.point_count):
            self.point_vis(i, transform_matrices[i])

    def vis_update(self):
        """Update the visualizer with all current points"""
        if not self.vis:
            print("Visualizer not running. Call vis_start() first.")
            return
        
        for frame in self.coordinate_frames:
            if frame is not None:
                self.vis.update_geometry(frame)
        for sphere in self.point_spheres:
            self.vis.update_geometry(sphere)
        for arrow in self.vector_arrows:
            self.vis.update_geometry(arrow)
        
        if self._persistent_links and self._demo_link_lines is not None:
            try:
                pts = np.vstack([p.astype(float) for p in self.last_positions])
                self._demo_link_lines.points = o3d.utility.Vector3dVector(pts)
                try:
                    self.vis.update_geometry(self._demo_link_lines)
                except Exception:
                    pass
            except Exception as e:
                print(f"Warning updating persistent links: {e}")

        self.vis.poll_events()
        self.vis.update_renderer()

    def pointlist_update(self, new_point_matrices):
        """Update the entire list of point matrices"""
        if new_point_matrices.shape != (self.point_count, 4, 4):
            raise ValueError(f"Expected shape ({self.point_count}, 4, 4), got {new_point_matrices.shape}")

        self.points_vis(new_point_matrices)

        if self._persistent_links and self._demo_link_lines is not None:
            try:
                pts = np.vstack([p.astype(float) for p in self.last_positions])
                self._demo_link_lines.points = o3d.utility.Vector3dVector(pts)
                if self.vis:
                    try:
                        self.vis.update_geometry(self._demo_link_lines)
                    except Exception:
                        try:
                            self.vis.add_geometry(self._demo_link_lines, reset_bounding_box=False)
                        except Exception:
                            pass
            except Exception as e:
                print(f"Warning updating demo links in pointlist_update: {e}")

        self.vis_update()

    def set_demo_links(self, pairs):
        """Set Nx2 index pairs to be linked for the demonstration"""
        try:
            if self._demo_link_lines is not None and self.vis:
                try:
                    self.vis.remove_geometry(self._demo_link_lines, reset_bounding_box=False)
                except Exception:
                    pass
        except Exception:
            pass

        if pairs is None or len(pairs) == 0:
            self._demo_link_pairs = None
            self._demo_link_lines = None
            self._persistent_links = False
            return

        self._demo_link_pairs = np.asarray(pairs, dtype=int).reshape(-1, 2)
        self._persistent_links = True

        pts = np.vstack([p.astype(float) for p in self.last_positions])
        ls = o3d.geometry.LineSet()
        ls.points = o3d.utility.Vector3dVector(pts)
        ls.lines = o3d.utility.Vector2iVector(self._demo_link_pairs)
        link_colors = [[0.0, 1.0, 1.0] for _ in range(self._demo_link_pairs.shape[0])]
        ls.colors = o3d.utility.Vector3dVector(link_colors)

        self._demo_link_lines = ls
        if self.vis:
            try:
                self.vis.add_geometry(self._demo_link_lines, reset_bounding_box=False)
            except Exception:
                pass

    def demonstrate_original_point(self):
        """Draw a demonstration at world origin (0,0,0)"""
        try:
            if self._orig_sphere is not None and self.vis:
                try:
                    self.vis.remove_geometry(self._orig_sphere, reset_bounding_box=False)
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if self._orig_axes is not None and self.vis:
                try:
                    self.vis.remove_geometry(self._orig_axes, reset_bounding_box=False)
                except Exception:
                    pass
        except Exception:
            pass

        sph = copy.deepcopy(self._sphere_templates[0]) if self._sphere_templates else o3d.geometry.TriangleMesh.create_sphere(radius=self.point_size)
        sph.paint_uniform_color([1.0, 1.0, 0.0])
        sph.translate([0.0, 0.0, 0.0])

        origin = np.array([0.0, 0.0, 0.0], dtype=float)
        x = np.array([1.0, 0.0, 0.0], dtype=float) * self.coordinate_size
        y = np.array([0.0, 1.0, 0.0], dtype=float) * self.coordinate_size
        z = np.array([0.0, 0.0, 1.0], dtype=float) * self.coordinate_size
        p0 = origin
        p1 = origin + x
        p2 = origin + y
        p3 = origin + z
        points = np.vstack([p0, p1, p2, p3])
        lines = np.array([[0,1], [0,2], [0,3]], dtype=int)
        colors = np.array([[1.0,0.0,0.0],
                           [0.0,1.0,0.0],
                           [0.0,0.0,1.0]], dtype=float)
        ls = o3d.geometry.LineSet()
        ls.points = o3d.utility.Vector3dVector(points)
        ls.lines = o3d.utility.Vector2iVector(lines)
        ls.colors = o3d.utility.Vector3dVector(colors)

        self._orig_sphere = sph
        self._orig_axes = ls
        if self.vis:
            try:
                self.vis.add_geometry(self._orig_sphere, reset_bounding_box=False)
                self.vis.add_geometry(self._orig_axes, reset_bounding_box=False)
            except Exception:
                pass

if __name__ == "__main__":
    pairs = [[0,1], [0,2], [1,2]]
    visualizer = Open3DVisualizer(
        point_count=3, 
        point_size=0.01, 
        coordinate_size=0.3, 
        pairs=pairs,
        show_axes=False,
        optimize_performance=True
    )

    visualizer.vis_start()
    visualizer.demonstrate_original_point()
    
    point_matrices = np.array([
        [[1, 0, 0, 0.5],
         [0, 1, 0, 0.0],
         [0, 0, 1, 0.0],
         [0, 0, 0, 1]],
        [[0, 1, 0, 0.0],
         [-1, 0, 0, 0.5],
         [0, 0, 1, 0.0],
         [0, 0, 0, 1]],
        [[0, 0, -1, 0.0],
         [0, 1, 0, 0.0],
         [1, 0, 0, 0.5],
         [0, 0, 0, 1]]
    ], dtype=float)
    
    while True:
        try:
            visualizer.pointlist_update(point_matrices)
        except KeyboardInterrupt:
            visualizer.vis_stop()
            print("Visualization stopped")
            break