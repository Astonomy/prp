import cv2

class ImageVisualizer:
    def __init__(self, binary_image, colored_image, target_image):
        self.binary_image = binary_image
        self.colored_image = colored_image
        self.target_image = target_image

    def visualize_results(self):
        cv2.imshow('Binary Image', self.binary_image)
        cv2.imshow('Connected Components', self.colored_image)
        cv2.imshow('Filtered Components', self.target_image)