import cv2
import numpy as np

class ImagePreprocessor:
    def __init__(self, image):
        self.image = image

    def resize_image_by_long_side(self, target_long_side=848):
        self.image = self._svd_denoising_color(self.image, k=50)
        height, width = self.image.shape[:2]
        if width > height:
            long_side = width
            short_side = height
        else:
            long_side = height
            short_side = width
        if long_side == target_long_side:
            return self.image
        ratio = target_long_side / long_side
        new_short_side = int(short_side * ratio)
        if width > height:
            new_width = target_long_side
            new_height = new_short_side
        else:
            new_width = new_short_side
            new_height = target_long_side
        self.image = cv2.resize(self.image, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
        return self.image

    def _svd_denoising_color(self, image, k=50):
        b, g, r = cv2.split(image)
        denoised_b = self._svd_denoising_single_channel(b, k)
        denoised_g = self._svd_denoising_single_channel(g, k)
        denoised_r = self._svd_denoising_single_channel(r, k)
        return cv2.merge([denoised_b, denoised_g, denoised_r])

    def _svd_denoising_single_channel(self, channel, k):
        U, S, VT = np.linalg.svd(channel, full_matrices=False)
        Sigma_k = np.zeros((k, k))
        np.fill_diagonal(Sigma_k, S[:k])
        U_k = U[:, :k]
        VT_k = VT[:k, :].T
        denoised_channel = U_k @ Sigma_k @ VT_k.T
        return np.clip(denoised_channel, 0, 255).astype(np.uint8)