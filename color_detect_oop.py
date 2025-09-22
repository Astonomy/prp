import time
import cv2
import numpy as np
from tkinter import Tk
from PIL import Image, ImageTk
from drawer_class import ResultDrawer
from preprocess_class import ImagePreprocessor
from visualizer_class import ImageVisualizer
from compliance_checker_class import ComplianceChecker
from socket_class import thisSocket


class ColorSegmentation:
    def __init__(self, image):
        self.image = image

    def segment(self,color='white'):
        hsv = cv2.cvtColor(self.image, cv2.COLOR_BGR2HSV)
        if color == 'white':
            lower_color = np.array([0, 0, 230])
            upper_color = np.array([180, 30, 255])
        elif color == 'black':
            lower_color = np.array([0, 0, 0])
            upper_color = np.array([180, 255, 50])
        else:
            raise ValueError("Unsupported color. Use 'white' or 'black'.")
        mask = cv2.inRange(hsv, lower_color, upper_color)
        segmented_image = cv2.bitwise_and(self.image, self.image, mask=mask)
        return segmented_image, mask

class RectangleDetector:
    """
    基础的四边形检测器
    只做轮廓提取 -> 近似四边形 -> 面积过滤
    返回 target -> list[dict]，每个 dict 含：
        centroid: 中心点
        endpoint: 箭头端点
        target_image: 目标图像
        rect: 外接矩形
        binary_image: 目标二值图
        colored_image: 目标彩色图
        arrow_angle: 箭头角度
    """
    def __init__(self):

        self.colors = [[142, 207, 201], [255, 190, 122], [250, 127, 111]]

    def detect(self, binary_image):
        binary_image = binary_image
        filtered_labels = np.zeros_like(binary_image)
        filtered_labels = cv2.cvtColor(filtered_labels, cv2.COLOR_GRAY2BGR)

        blurred = cv2.GaussianBlur(binary_image, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)
        
        targets = []
        idx = 0
        for c in contours:
            epsilon = 0.045 * cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, epsilon, True)
            area = cv2.contourArea(approx)

            if len(approx) == 4 and 1000 < area < 6000:
                rect = cv2.minAreaRect(c)
                center, size, angle = rect
                center = tuple(map(int, center))
                size = tuple(map(int, size))
                length = max(size)

                # 计算 endpoint 与 arrow_angle
                if length == size[0]:
                    endpoint = (int(center[0] + length * np.cos(np.radians(angle))),
                               int(center[1] + length * np.sin(np.radians(angle))))
                    arrow_angle = -angle
                else:
                    endpoint = (int(center[0] + length * np.sin(np.radians(angle))),
                               int(center[1] - length * np.cos(np.radians(angle))))
                    arrow_angle = 90 - angle

                # 绘制检测结果为filtered_labels
                # 1. 先画填充掩膜
                cv2.drawContours(filtered_labels, [approx], -1,
                                self.colors[idx % len(self.colors)], cv2.FILLED)
                # 2. 再画白色边框、箭头、圆心、文字
                cv2.drawContours(filtered_labels,
                                [cv2.boxPoints(rect).astype(int)], 0,
                                (255, 255, 255), 2)
                cv2.arrowedLine(filtered_labels, center, endpoint,
                               (255, 255, 255), 2)
                cv2.circle(filtered_labels, center, 5, (255, 255, 255), -1)
                cv2.putText(filtered_labels, str(idx),
                           (center[0] + 30, center[1] + 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5,
                           (255, 255, 255), 2)

                target = {
                    "centroid": center,
                    "endpoint": endpoint,
                    "target_image": filtered_labels,
                    "rect": rect,
                    "binary_image": binary_image,
                    "colored_image": filtered_labels,
                    "arrow_angle": arrow_angle
                }
                targets.append(target)
                idx += 1

        return targets,filtered_labels
    
    def detect_largest(self, binary_image):

        blurred = cv2.GaussianBlur(binary_image, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)

        max_area = 0
        for c in contours:
            epsilon = 0.045 * cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, epsilon, True)
            area = cv2.contourArea(approx)

            if len(approx) == 4 and area > max_area:
                rect = cv2.minAreaRect(c)
                max_area = area

        box = cv2.boxPoints(rect)                # 4 个顶点 (float)
        box = np.round(box)                      # 转成整数

        # 取包围盒
        x_min, y_min = box[:, 0].min(), box[:, 1].min()
        x_max, y_max = box[:, 0].max(), box[:, 1].max()

        top_left = (x_min, y_min)
        bottom_right = (x_max, y_max)

        max_region = (((x_min + x_max) / 2.0, (y_min + y_max) / 2.0),
          x_max - x_min,
          y_max - y_min)

        return top_left, bottom_right, max_region

    
def main(camera_index=3,visualize=True):
    # 初始化摄像头
    cap = cv2.VideoCapture(camera_index)  # 参数0表示第一个摄像头

    # 初始化振盘连接
    # vibration = thisSocket('192.168.43.19', '8888')

    # 初始化机械臂连接
    # roboticArm = thisSocket("host to roboticArm", "port to robotic arm")

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    # 默认外框参数
    box_top_left = (159, 87)
    box_bottom_right = (690, 520)
    x_min, y_min = box_top_left
    x_max, y_max = box_bottom_right
    max_region = (((x_min + x_max) / 2.0, (y_min + y_max) / 2.0),
          x_max - x_min,
          y_max - y_min)
    box_color = (0, 0, 255)  # 红色
    box_thickness = 2

    try:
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

            # 基于颜色分割检测目标
            segmentation = ColorSegmentation(processed_image)
            # 分割白色物料
            segmented_image, mask = segmentation.segment()
            gray_segmented = cv2.cvtColor(segmented_image, cv2.COLOR_BGR2GRAY)
            _, binary_image = cv2.threshold(gray_segmented, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

            # 矩形检测
            rect_analyzer = RectangleDetector()
            targets, filtered_labels = rect_analyzer.detect(binary_image)
            
            # 黑色背景检测
            """
            segment_largest, mask = segmentation.segment(color='black')
            gray_largest = cv2.cvtColor(segment_largest, cv2.COLOR_BGR2GRAY)
            _, binary_largest = cv2.threshold(gray_largest, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
            box_top_left, box_bottom_right, max_region = rect_analyzer.detect_largest(binary_largest)
            """

            # 绘制结果
            drawer = ResultDrawer(processed_image, targets)
            result_image = drawer.draw()

            # 在结果图像上绘制红框
            filtered_with_box = filtered_labels.copy()
            cv2.rectangle(filtered_with_box, box_top_left, box_bottom_right, box_color, box_thickness)

            # 合规性检查
            checker = ComplianceChecker(targets, processed_image.shape, region=max_region)
            is_compliant, violations, violation_items = checker.check_compliance()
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
                vibration.check_send('0100')
                vibration.check_send('0010')
                vibration.check_send('0001')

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

            if visualize:
                # 可视化结果
                visualizer = ImageVisualizer(binary_image, filtered_with_box, result_image)
                visualizer.visualize_results()

            # 控制帧率
            time.sleep(1)

            # 按下 'q' 键退出循环
            if cv2.waitKey(0) & 0xFF == ord('q'):
                break
    finally:
        # 释放资源并关闭窗口
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()