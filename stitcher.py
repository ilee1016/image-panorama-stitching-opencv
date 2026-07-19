import sys, os
import numpy as np
import cv2


def load_dataset(image_paths):
    """Load images and their corresponding point files from disk."""
    dataset = []
    num_points = None

    for image_path in image_paths:
        image = cv2.imread(image_path)
        if image is None:
            print('error loading', image_path)
            sys.exit(1)

        h, w = image.shape[:2]
        print('loaded {}x{} image from {}'.format(h, w, image_path))

        points_path = os.path.splitext(image_path)[0] + '.txt'
        try:
            points = np.genfromtxt(points_path)
        except OSError:
            print('error reading', points_path)
            sys.exit(1)

        assert len(points.shape) == 2 and points.shape[1] == 2

        if num_points is None:
            num_points = len(points)
        else:
            assert num_points == len(points), \
                'all point files must have the same number of correspondences'

        points = points.reshape(num_points, 1, 2).astype(np.float32)
        print('read {} points from {}'.format(len(points), points_path))

        dataset.append((image, points))

    return dataset


def stitch(img1, pts1, img2, pts2):
    """
    Warp img2 into img1's coordinate frame using a homography estimated
    from corresponding point pairs, then blend the two images.

    Returns the blended panorama as a uint8 BGR array.
    """
    # Estimate the 3x3 projective transformation mapping img2 -> img1
    H, _ = cv2.findHomography(pts2, pts1)

    h1, w1 = img1.shape[:2]
    h2, w2 = img2.shape[:2]

    # Find where img2's corners land in img1's coordinate frame
    corners2 = np.array([[0, 0], [w2, 0], [w2, h2], [0, h2]],
                        dtype=np.float32).reshape(-1, 1, 2)
    warped_corners2 = cv2.perspectiveTransform(corners2, H)

    corners1 = np.array([[0, 0], [w1, 0], [w1, h1], [0, h1]],
                        dtype=np.float32).reshape(-1, 1, 2)

    # Compute the bounding box that contains both images
    all_corners = np.concatenate((warped_corners2, corners1), axis=0)
    x0, y0, canvas_w, canvas_h = cv2.boundingRect(all_corners)

    # Translate so the top-left of the bounding box lands at the origin
    T = np.array([[1, 0, -x0],
                  [0, 1, -y0],
                  [0, 0,  1]], dtype=np.float32)

    # Warp img2 with the composed transform T @ H, img1 with translation only
    warped2 = cv2.warpPerspective(img2, T @ H, (canvas_w, canvas_h))
    warped1 = cv2.warpPerspective(img1, T,     (canvas_w, canvas_h))

    # Blend: simple 50/50 average across the full canvas
    blended = (warped1.astype(np.float32) / 2
               + warped2.astype(np.float32) / 2).astype(np.uint8)

    return blended


def main():
    if len(sys.argv) < 3:
        print('usage: python stitcher.py IMAGE1 IMAGE2')
        sys.exit(1)

    dataset = load_dataset(sys.argv[1:])
    print()

    img1, pts1 = dataset[0]
    img2, pts2 = dataset[1]

    print('stitching images...')
    panorama = stitch(img1, pts1, img2, pts2)

    output_path = 'output.jpg'
    cv2.imwrite(output_path, panorama)
    print('saved', output_path)


if __name__ == '__main__':
    main()
