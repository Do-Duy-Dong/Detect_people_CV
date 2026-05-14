# People Counting Through Line

Demonstrates people counting by line crossing using YOLOv8 detection and tracking.

## Features

- Detects only class `person` with YOLOv8.
- Tracks IDs across frames using ByteTrack or BoT-SORT.
- Counts IN/OUT by checking when a tracked center point crosses the counting line.
- Visualizes bounding boxes, IDs, center points, and counts on the output video.
- Writes a JSON summary of results after processing.

## Requirements

- Python 3.9+ (tested with 3.13)
- `ultralytics`
- `opencv-python`
- `fastapi`
- `uvicorn`
- `python-multipart`

Install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -U ultralytics opencv-python fastapi uvicorn python-multipart
```

## Usage

Basic example with default horizontal line at mid-height:

```bash
python main.py --source videos/input.mp4
```

Custom output and confidence:

```bash
python main.py --source videos/input.mp4 --output outputs/result.mp4 --conf 0.35
```

Custom line by two points (supports horizontal, vertical, or diagonal):

```bash
python main.py --source videos/input.mp4 --line-points 300,500,900,300
```
-- line-points là toạ độ vạch kẻ

## React + FastAPI UI

Start backend API:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.app:app --reload
```

Start frontend:

```bash
cd frontend
npm install
npm run dev
```

UI flow:
- Upload video
- See the first frame and its dimensions
- Enter line points (x1, y1, x2, y2)
- Preview line
- Run counting and download results
## Arguments

- `--source` (required): path to input video.
- `--output`: path to output video (default: `outputs/result.mp4`).
- `--line-position`: line position as ratio of frame height when `--line-points` is not provided (default: `0.5`).
- `--line-points`: line as `x1,y1,x2,y2` for any orientation.
- `--conf`: detection confidence threshold (default: `0.35`).
- `--tracker`: tracker config (default: `bytetrack.yaml`, can be `botsort.yaml`).

## Output

- Realtime window named "People Counting" showing the processed frames.
- Annotated video saved to `--output`.
- JSON summary saved to `outputs/count_result.json`:

```json
{
  "total_in": 0,
  "total_out": 0,
  "current_people": 0,
  "source": "videos/input.mp4",
  "output_video": "outputs/result.mp4"
}
```

## Notes

- Press `q` to stop early.
- The first run may download `yolov8n.pt` automatically.
- If you want to flip IN/OUT direction, swap the two points in `--line-points`.
