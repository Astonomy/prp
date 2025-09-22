import numpy as np
import cv2

class ComplianceChecker:
    def __init__(self, targets, image_shape, region=None):
        self.targets = targets
        self.image_shape = image_shape
        self.region = region

    def check_compliance(self, center_margin=0.2, safety_distance=1):
        violations = []
        violation_items = []
        if len(self.targets) != 3:
            violations.append(f"检测到 {len(self.targets)} 个物体需要正好3个")
        height, width = self.image_shape[:2]
        
        # 检查物体间距
        for i in range(len(self.targets)):
            for j in range(i + 1, len(self.targets)):
                angle_i = np.radians(self.targets[i]["arrow_angle"])
                dir_vector_i = np.array([np.cos(angle_i), np.sin(angle_i)])
                angle_j = np.radians(self.targets[j]["arrow_angle"])
                dir_vector_j = np.array([np.cos(angle_j), np.sin(angle_j)])
                vec_ij = np.array(self.targets[j]["centroid"]) - np.array(self.targets[i]["centroid"])
                vec_ji = -vec_ij
                proj_i_on_j = np.abs(np.dot(vec_ij, dir_vector_j))
                proj_j_on_i = np.abs(np.dot(vec_ji, dir_vector_i))
                perp_dist_i_to_j = np.linalg.norm(vec_ij - proj_i_on_j * dir_vector_j)
                perp_dist_j_to_i = np.linalg.norm(vec_ji - proj_j_on_i * dir_vector_i)
                if proj_i_on_j < safety_distance and perp_dist_i_to_j < safety_distance / 2:
                    violations.append(f"物体 {i} 在物体 {j} 的长轴安全区内 (投影距离: {proj_i_on_j:.1f}px, 垂直距离: {perp_dist_i_to_j:.1f}px)")
                    violation_items.append(i)
                if proj_j_on_i < safety_distance and perp_dist_j_to_i < safety_distance / 2:
                    violations.append(f"物体 {j} 在物体 {i} 的长轴安全区内 (投影距离: {proj_j_on_i:.1f}px, 垂直距离: {perp_dist_j_to_i:.1f}px)")
                    violation_items.append(j)
        
        if self.region is not None:
            center, l, w = self.region
            center_x, center_y = center
            margin_x = l / 2
            margin_y = w / 2
            center_zone = (center_x - margin_x + safety_distance, center_y - margin_y + safety_distance, center_x + margin_x - safety_distance, center_y + margin_y - safety_distance)
            for i, target in enumerate(self.targets):
                rect = target["rect"]
                box = cv2.boxPoints(rect)
                # 取包围盒
                x_min, y_min = box[:, 0].min(), box[:, 1].min()
                x_max, y_max = box[:, 0].max(), box[:, 1].max()
                
                isOutside = x_min < center_zone[0] or x_max > center_zone[2] or y_min < center_zone[1] or y_max > center_zone[3]

                if isOutside:
                    violation_items.append(i)
                    violations.append(f"物体 {i} 的边框超出矩形安全区域")
        
        # 不再使用，总是传入region
        else:
            center_x, center_y = width / 2, height / 2
            margin_x = width * center_margin / 2
            margin_y = height * center_margin / 2
            center_zone = (center_x - margin_x, center_y - margin_y, center_x + margin_x, center_y + margin_y)
            for i, target in enumerate(self.targets):
                cx, cy = target["centroid"]
                if not (center_zone[0] <= cx <= center_zone[2] or center_zone[1] <= cy <= center_zone[3]):
                    violations.append(f"物体 {i} 的质心 ({cx}, {cy}) 超出中心安全区域")
        
        return len(violations) == 0, violations, violation_items

