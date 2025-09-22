import cv2

class ResultDrawer:
    def __init__(self, image, targets):
        self.image = image
        self.targets = targets

    def draw(self):
        result_image = self.image.copy()
        for target in self.targets:
            centroid = target["centroid"]
            centroid = (int(centroid[0]), int(centroid[1]))
            cv2.circle(result_image, centroid, 5, (255, 255, 255), -1)
            cv2.putText(result_image, f"Target {centroid}", (centroid[0] + 30, centroid[1] + 30), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2)
        return result_image