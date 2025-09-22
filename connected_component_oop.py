import cv2
import numpy as np
from tkinter import Tk
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from drawer_class import ResultDrawer
from preprocess_class import ImagePreprocessor
from compliance_checker_class import ComplianceChecker
from visualizer_class import ImageVisualizer
from socket_class import thisSocket
import time

class ConnectedComponentAnalyzer:
    def __init__(self, image):
        self.image = image
        self.gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        _, self.binary_image = cv2.threshold(self.gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        self.num_labels, self.labels, self.stats, self.centroids = cv2.connectedComponentsWithStats(self.binary_image, connectivity=8)
        self.colors = [[142, 207, 201], [255, 190, 122], [250, 127, 111]]
        self.kernel = np.ones((5, 5), np.uint8)

    def analyze(self):
        colored_labels = np.zeros_like(self.image)
        colored_labels = cv2.dilate(colored_labels, self.kernel, iterations=1)
        colored_labels = cv2.erode(colored_labels, self.kernel, iterations=1)
        filtered_labels = np.zeros_like(colored_labels)
        targets = []
        i = 0
        for label in range(1, self.num_labels):
            area = self.stats[label, cv2.CC_STAT_AREA]
            contours, _ = cv2.findContours((self.labels == label).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            epsilon = 0.045 * cv2.arcLength(contours[0], True)
            approx = cv2.approxPolyDP(contours[0], epsilon, True)
            if len(approx) == 4 and 1000 < area < 6000:
                filtered_labels[self.labels == label] = self.colors[i]
                rect = cv2.minAreaRect(contours[0])
                center, size, angle = rect
                center = tuple(map(int, center))
                size = tuple(map(int, size))
                length = max(size)
                if length == size[0]:
                    endpoint = (int(center[0] + length * np.cos(np.radians(angle))),
                                int(center[1] + length * np.sin(np.radians(angle))))
                    arrow_angle = -angle
                else:
                    endpoint = (int(center[0] + length * np.sin(np.radians(angle))),
                                int(center[1] - length * np.cos(np.radians(angle))))
                    arrow_angle = 90 - angle
                centroid = tuple(map(int, self.centroids[label]))
                new_size = (rect[1][0] + 75, rect[1][1] + 75)
                center = rect[0]
                new_rect = (center, new_size, rect[2])
                new_box = cv2.boxPoints(new_rect).astype(int)
                cv2.drawContours(filtered_labels, [cv2.boxPoints(rect).astype(int)], 0, (255, 255, 255), 2)
                cv2.drawContours(filtered_labels, [new_box], 0, (255, 0, 0), 2)
                cv2.arrowedLine(filtered_labels, centroid, endpoint, (255, 255, 255), 2)
                cv2.circle(filtered_labels, centroid, 5, (255, 255, 255), -1)
                cv2.putText(filtered_labels, str(i), (centroid[0] + 30, centroid[1] + 30), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2)
                # print(f"The filtered area {i}: Connected Component {label} - Area: {self.stats[label, cv2.CC_STAT_AREA]}, Position: {self.stats[label, cv2.CC_STAT_LEFT]}, {self.stats[label, cv2.CC_STAT_TOP]}, Size: {self.stats[label, cv2.CC_STAT_WIDTH]}, {self.stats[label, cv2.CC_STAT_HEIGHT]}")
                # print(f"The center of the area {i}: {centroid},Direction Angle: {arrow_angle}")
                i += 1
                target = {
                    "centroid": centroid,
                    "endpoint": endpoint,
                    "target_image": filtered_labels,
                    "rect": rect,
                    "binary_image": self.binary_image,
                    "colored_image": colored_labels,
                    "arrow_angle": arrow_angle
                }
                targets.append(target)
        return targets, filtered_labels

class LargestRectDetector:
    def __init__(self, image):
        self.image = image
        self.gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        self.equalized = clahe.apply(self.gray)
        self.binary_image = cv2.adaptiveThreshold(self.equalized, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
        self.num_labels, self.labels, self.stats, _ = cv2.connectedComponentsWithStats(self.binary_image, connectivity=8)
        self.kernel = np.ones((5, 5), np.uint8)

    def detect_largest_rect(self):
        colored_labels = np.zeros_like(self.image)
        colored_labels = cv2.dilate(colored_labels, self.kernel, iterations=1)
        colored_labels = cv2.erode(colored_labels, self.kernel, iterations=1)
        max_area = 4000
        max_rect = None
        max_region = None
        for label in range(1, self.num_labels):
            area = self.stats[label, cv2.CC_STAT_AREA]
            contours, _ = cv2.findContours((self.labels == label).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if area > max_area:
                rect = cv2.minAreaRect(contours[0])
                center, size, angle = rect
                center = tuple(map(int, center))
                size = tuple(map(int, size))
                length = size[0]
                width = size[1]
                max_region = (center, length, width)
                max_area = area
                max_rect = rect
        return max_region, max_rect

def main(camera_index=3,visualize=True):
    # 初始化摄像头
    cap = cv2.VideoCapture(camera_index)  # 参数0表示第一个摄像头

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    # 初始化振盘连接
    # vibration = thisSocket('192.168.43.19', '8888')

    # 初始化机械臂连接
    # roboticArm = thisSocket("host to roboticArm", "port to robotic arm")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("无法获取帧")
            break

        # 单帧测试
        # frame = cv2.imread(r"F:\sjtu\prp\test\14.jpg")

        # 计时器
        # startTime = time.perf_counter()

        # 预处理图像
        preprocessor = ImagePreprocessor(frame)
        processed_image = preprocessor.resize_image_by_long_side(target_long_side=848)

        # 目标检测
        estimator = ConnectedComponentAnalyzer(processed_image)
        targets, filtered_labels = estimator.analyze()
        # 绘制结果
        drawer = ResultDrawer(processed_image, targets)
        result_image = drawer.draw()

        # 检测最大矩形
        detector = LargestRectDetector(processed_image)
        max_region, max_rect = detector.detect_largest_rect()

        # 绘制最大矩形（如果存在）
        filtered_with_box = filtered_labels.copy()
        if max_region is not None:
            cv2.drawContours(filtered_with_box, [cv2.boxPoints(max_rect).astype(int)], 0, (0, 255, 0), 2)

        # 合规性检查
        checker = ComplianceChecker(targets, processed_image.shape, region=max_region)
        is_compliant, violations, violation_items = checker.check_compliance()

         # 先发送合规目标至机械臂使其夹取
        """
        for i, target in enumerate(targets):
            if not i in violation_items:
                roboticArm.send(target)
        sleep(5)
        """
            
        # 发送振动信息至振盘
        """
        if len(violation_items) == 0:
            vibration.check_send('1000')

        # 具体发送信息以振盘摆放和摄像头位置为准
        else:
            violation_item = violation_items[0]
            for i,target in enumerate(targets):
                if i == violation_item:
                    center = target["centroid"]
                    h, w = processed_image.shape[:2]
                    if center[0] < w / 2 and center[1] < h / 2:
                        vibration.check_send('0010')
                    elif center[0] >= w / 2 and center[1] < h / 2:
                        vibration.check_send('0001')
                    elif center[0] >= w / 2 and center[1] >= h / 2:
                        vibration.check_send('1000')
                    else:
                        vibration.check_send('0100')
        """

        # 显示合规性检查结果
        print("\n===== 合规性检查结果 =====")
        if is_compliant:
            print("所有物体均符合要求。")
        else:
            print("发现以下违规情况：")
            for violation in violations:
                print(f"- {violation}")

        # 运行计时
        # endTime = time.perf_counter()
        # print("Time to run: ", endTime - startTime)

        if visualize:
            # 可视化结果
            visualizer = ImageVisualizer(estimator.binary_image, filtered_with_box, result_image)
            visualizer.visualize_results()

        # 按下'q'键退出循环
        if cv2.waitKey(0) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()