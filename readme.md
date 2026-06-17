# Video Resizer

A Python command-line tool for resizing `.mp4` videos using FFmpeg.

The script automatically detects whether the video can be resized directly without cropping. If the target resolution has a different aspect ratio than the original video, the script scales the video to cover the full target resolution and then crops it based on a user-defined anchor position.

## Features

* Resize `.mp4` videos to a specific resolution.
* Automatically decides whether cropping is required.
* Supports crop anchor positions from `1` to `9`.
* Saves the output video in the same folder as the original file.
* Adds a `_resizedWIDTHxHEIGHT` suffix to the output filename.
* Keeps the audio stream without recompression.
* Uses FFmpeg for high-quality video processing.
* Supports Windows-style paths when running from WSL, if path normalization is enabled.
* Generates MP4 files compatible with Windows Explorer and common video editors when using `yuv420p`.

## Requirements

You need Python 3 and FFmpeg installed.

### Install FFmpeg

#### macOS

```bash
brew install ffmpeg
```

#### Ubuntu / WSL

```bash
sudo apt update
sudo apt install ffmpeg
```

#### Windows

Download FFmpeg from the official FFmpeg website or a trusted FFmpeg build provider, then add it to your system `PATH`.

To verify the installation:

```bash
ffmpeg -version
ffprobe -version
```

## Usage

```bash
python resize_video.py VIDEO_PATH RESOLUTION ANCHOR
```

### Arguments

| Argument     | Description                                                                |
| ------------ | -------------------------------------------------------------------------- |
| `VIDEO_PATH` | Path to the `.mp4` video file.                                             |
| `RESOLUTION` | Target resolution in `WIDTHxHEIGHT` format. Example: `1920x1080`.          |
| `ANCHOR`     | Crop anchor position from `1` to `9`. Used only when cropping is required. |

## Crop Anchor Positions

When the source video and target resolution have different aspect ratios, the video must be cropped. The anchor defines which part of the video should be preserved.

```text
1  2  3
4  5  6
7  8  9
```

| Anchor | Area preserved |
| ------ | -------------- |
| `1`    | Top-left       |
| `2`    | Top-center     |
| `3`    | Top-right      |
| `4`    | Middle-left    |
| `5`    | Center         |
| `6`    | Middle-right   |
| `7`    | Bottom-left    |
| `8`    | Bottom-center  |
| `9`    | Bottom-right   |

## Examples

Resize a video to `1920x1080`, keeping the center if cropping is required:

```bash
python resize_video.py video.mp4 1920x1080 5
```

Resize a vertical video to `1080x1920`, keeping the top-center area:

```bash
python resize_video.py video.mp4 1080x1920 2
```

Resize a video from WSL using a Linux-style path:

```bash
python resize_video.py "/mnt/d/Videos/Backdrops/Backdrop_cintas.mp4" 1922x502 5
```

Resize a video from WSL using a Windows-style path, if automatic path normalization is enabled:

```bash
python resize_video.py "D:\OneDrive\Festival 2026\Videos\Finales\NuevoLeon\Clouds.mp4" 1380x880 5
```

## Output File

The resized video is saved in the same folder as the input file.

For example:

```bash
python resize_video.py Clouds.mp4 1380x880 5
```

Creates:

```text
Clouds_resized1380x880.mp4
```

## How It Works

The script first reads the original video resolution using `ffprobe`.

If the original aspect ratio matches the target aspect ratio, the script only resizes the video:

```text
1920x1080 -> 1280x720
```

If the aspect ratio is different, the script scales the video until it fully covers the target resolution, then crops the excess area based on the selected anchor:

```text
1920x1080 -> 1080x1920
```

This prevents black bars and ensures the final video fully matches the requested resolution.

## Quality Notes

Changing video resolution always modifies the image data.

If you reduce the resolution, some detail is lost because the final video has fewer pixels. If cropping is required, part of the original image is removed.

For maximum visual quality and compatibility, the recommended encoding settings are:

```bash
-c:v libx264
-crf 14
-preset slow
-pix_fmt yuv420p
-profile:v high
-level 4.2
```

These settings create a high-quality MP4 file that is more compatible with Windows Explorer thumbnails and video editors such as MAGIX Video deluxe Premium.

### CRF Recommendations

| CRF  | Quality        | File Size    |
| ---- | -------------- | ------------ |
| `10` | Extremely high | Very large   |
| `14` | Excellent      | Large        |
| `16` | Very good      | Medium-large |
| `18` | High           | Medium       |

Lower CRF values produce better quality and larger files.

## Compatibility Notes

Using lossless H.264 with `-crf 0` may generate files that play correctly in VLC but do not display thumbnails in Windows Explorer or do not import correctly in some video editors.

For better compatibility, use:

```bash
-pix_fmt yuv420p
-profile:v high
```

instead of relying on H.264 lossless output.

## Common Issues

### File not found when using a Windows path in WSL

If you run the script from WSL or Linux, Windows paths like this will not work directly:

```text
D:\Videos\video.mp4
```

Use the WSL path instead:

```text
/mnt/d/Videos/video.mp4
```

Or convert the path with:

```bash
wslpath "D:\Videos\video.mp4"
```

### Invalid resolution error

The resolution must use integer values only.

Valid:

```text
1920x1080
1380x880
1922x502
```

Invalid:

```text
1920x1080.5
1922x502.9
```

For H.264 MP4 compatibility, both width and height should be even numbers.

## License

This project is intended for personal and internal video processing workflows. Add your preferred license here if you plan to publish or distribute it.
