# Panorama Stitcher

Stitch two overlapping photographs into a single wide-angle panorama using homography estimation and perspective warping.

![Sample panorama output](samples/output.jpg)

---

## Overview

Given two photos taken from the same vantage point at different angles, this tool computes the 2D projective transformation (homography) that maps one image's coordinate frame onto the other's, warps both images onto a shared canvas, and blends them into a seamless panorama.

The pipeline requires the user to identify a small set of corresponding landmark points across the two images. A companion interactive GUI tool is included for this step.

---

## Algorithm

### 1. Correspondence input

For each image pair, a set of matching point coordinates is stored in a plain-text `.txt` file alongside each image. These are picked interactively using `pick_points.py` (see [Usage](#usage)).

### 2. Homography estimation

A 3×3 projective transformation matrix **H** is estimated from the point correspondences using Direct Linear Transform (DLT) with RANSAC for robustness to outliers:

```
H = argmin ||[pts2 → pts1]||
```

**H** encodes any combination of rotation, translation, scaling, and perspective distortion — the full 8 degrees of freedom of a planar homography.

### 3. Canvas sizing

Both images' corner points are projected through **H** to determine where each image lands in the shared output frame. A bounding rectangle over all projected corners gives the final canvas dimensions.

### 4. Translation offset

A translation matrix **T** shifts the coordinate origin so no image content falls at negative pixel coordinates:

```
T = [[1, 0, -x0],
     [0, 1, -y0],
     [0, 0,   1]]
```

### 5. Perspective warp

- Image 2 is warped with the composed transform `M = T @ H`
- Image 1 is warped with the translation only `T`

Both are rendered onto the same canvas using bilinear interpolation.

### 6. Blending

The two warped images are averaged with equal weight (50/50) to produce the final panorama.

---

## Pipeline Diagram

```
Image 1 ──┬── pick_points.py ──► pts1 ──┐
           │                             ├──► findHomography ──► H
Image 2 ──┴── pick_points.py ──► pts2 ──┘
                                              │
                                              ▼
                                    Compute bounding box
                                              │
                                              ▼
                             Build translation offset T
                                              │
                              ┌───────────────┴───────────────┐
                              ▼                               ▼
                     warpPerspective(img2, T@H)    warpPerspective(img1, T)
                              │                               │
                              └───────────────┬───────────────┘
                                              ▼
                                     50/50 blend
                                              │
                                              ▼
                                         output.jpg
```

---

## Installation

**Requirements:** Python 3.8+

```bash
git clone https://github.com/your-username/panorama-stitcher.git
cd panorama-stitcher
pip install -r requirements.txt
```

---

## Usage

### Step 1 — Pick correspondence points

For each image in a pair, identify matching landmarks (windows, corners, signs, etc.) and save their coordinates:

```bash
python pick_points.py samples/snow_left.png
python pick_points.py samples/snow_right.png
```

**Controls:**

| Key / Action | Effect |
|---|---|
| Click | Add a new point |
| Drag | Move existing point |
| `[` / `]` | Select previous / next point |
| `{` / `}` | Reorder current point |
| `+` / `-` | Zoom in / out |
| `w a s d` | Pan the view |
| `c` | Center view on current point |
| `p` | Delete current point |
| `Space` | Reset view |
| `ESC` | Save and quit |

Points are saved to a `.txt` file with the same basename as the image (e.g., `snow_left.txt`). The files are automatically reloaded on the next run, so sessions are resumable.

> Points must be picked in the same order across both images — point 1 in the left image must correspond to point 1 in the right image.

### Step 2 — Stitch

```bash
python stitcher.py samples/snow_left.png samples/snow_right.png
```

Output is written to `output.jpg` in the current directory.

---

## Sample Results

The `samples/` directory contains a pair of high-resolution snow landscape photographs with pre-picked correspondences (6 point pairs). Running the stitcher on this pair produces a wide panorama:

```bash
python stitcher.py samples/snow_left.png samples/snow_right.png
# → saved output.jpg
```

---

## Limitations

- **Naive blending:** The 50/50 average blend can produce a visible seam or ghosting in the overlap region, especially when the two images have different exposures or when black (zero) pixels from warped non-content areas are included in the average.
- **Manual correspondences:** Point pairs must be picked by hand. There is no automatic feature detection.
- **Two images only:** The pipeline supports exactly one image pair. Chaining multiple images into a longer panorama is not implemented.
- **Pure rotation assumed:** The homography model is exact when the camera rotates about its optical center with no translational baseline. Scenes with depth variation and parallax will show misalignment.

---

## Future Improvements

- **Automatic feature matching** using SIFT or ORB to eliminate manual point picking
- **Weighted blending** (distance-to-border or multi-band) to eliminate seam artifacts
- **Proper overlap mask** to exclude zero-pixel regions from the average
- **Multi-image support** to chain N images into a full panorama
- **Exposure compensation** before blending for images shot under varying light

---

## Project Structure

```
panorama-stitcher/
├── stitcher.py         # Core stitching pipeline
├── pick_points.py      # Interactive point-picking utility
├── requirements.txt
├── LICENSE
└── samples/
    ├── snow_left.png   # Sample input (left frame)
    ├── snow_left.txt   # Corresponding point coordinates
    ├── snow_right.png  # Sample input (right frame)
    ├── snow_right.txt  # Corresponding point coordinates
    └── output.jpg      # Pre-generated sample panorama
```

---

## Acknowledgments

The interactive `pick_points.py` utility was adapted from an original point-picking tool by Matt Zucker.
