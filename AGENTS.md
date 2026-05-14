# Agent Instructions (DetectPerson)

Bạn là senior Python Computer Vision engineer. Hãy code cho tôi một project Python hoàn chỉnh để đếm người đi qua vạch trong video.

MỤC TIÊU
Tôi cần hệ thống "People Counting Through Line" với 2 output chính:
1. Kết quả số lượng cuối cùng:
   - Total IN
   - Total OUT
   - Current people = Total IN - Total OUT
2. Video realtime/visualization:
   - Khi chạy phải mở cửa sổ hiển thị video đang xử lý.
   - Trên video phải vẽ bounding box người, track ID, vạch đếm, số IN/OUT/CURRENT.
   - Đồng thời lưu video đã annotate ra file output.

YÊU CẦU KỸ THUẬT
- Dùng Python.
- Dùng OpenCV để đọc video, hiển thị video và lưu video output.
- Dùng Ultralytics YOLO để detect class "person".
- Dùng YOLO tracking với ByteTrack hoặc BoT-SORT để gán ID cho từng người qua nhiều frame.
- Không dùng face recognition. Đây là bài toán person detection + tracking + line crossing counting.
- Input là video file, ví dụ: videos/input.mp4.
- Output là:
  - Terminal in kết quả cuối cùng.
  - File video: outputs/result.mp4.
  - File JSON kết quả: outputs/count_result.json.

LOGIC ĐẾM
- Đặt một counting line ngang mặc định ở giữa frame: line_y = height // 2.
- Với mỗi track_id của class person:
  - Lấy center point của bounding box.
  - Lưu vị trí center_y ở frame trước.
  - Nếu previous_y < line_y <= current_y thì tính là IN.
  - Nếu previous_y > line_y >= current_y thì tính là OUT.
- Mỗi lần crossing hợp lệ thì tăng count tương ứng.
- Cần tránh đếm lặp do người đứng gần vạch:
  - Mỗi track_id chỉ được đổi trạng thái khi thực sự đi từ một phía sang phía còn lại.
  - Lưu last_side hoặc last_direction cho từng track_id.
  - Không được count liên tục nếu center dao động quanh line.

YÊU CẦU FILE main.py
- Có argparse để chạy được dạng:
  python main.py --source videos/input.mp4 --output outputs/result.mp4 --line-position 0.5 --conf 0.35 --tracker bytetrack.yaml
- --source: đường dẫn video input.
- --output: đường dẫn video output.
- --line-position: vị trí vạch theo tỉ lệ chiều cao frame, mặc định 0.5.
- --conf: confidence threshold, mặc định 0.35.
- --tracker: mặc định bytetrack.yaml.
- Có kiểm tra lỗi nếu video không mở được.
- Tự tạo thư mục outputs nếu chưa có.
- Khi bấm phím q thì dừng.
- Khi xử lý xong phải release cap, writer và destroy windows.
- In kết quả cuối cùng rõ ràng:
  Processing finished.
  Total IN: ...
  Total OUT: ...
  Current people: ...
- Ghi file outputs/count_result.json với nội dung:
  {
    "total_in": ...,
    "total_out": ...,
    "current_people": ...,
    "source": "...",
    "output_video": "..."
  }

YÊU CẦU VISUALIZATION
- Vẽ bounding box quanh người.
- Vẽ track ID phía trên box, ví dụ "ID 5".
- Vẽ center point của người.
- Vẽ counting line màu nổi bật.
- Ghi text trên góc trái:
  IN: ...
  OUT: ...
  CURRENT: ...
- Ghi hướng dẫn nhỏ:
  Press q to quit
LƯU Ý QUAN TRỌNG
- Chỉ detect class person, bỏ qua các class khác.
- Code phải chạy được ngay sau khi cài requirements.
- Không viết code giả.
- Không yêu cầu dataset train lại, dùng YOLO pretrained.
- Không làm frontend, không làm API, không làm face recognition.
- Ưu tiên code rõ ràng, dễ hiểu, có comment vừa đủ.
- Nếu cần model, dùng yolov8n.pt hoặc model Ultralytics lightweight phù hợp.
- Sau khi code xong, hãy kiểm tra lại import, biến, logic crossing line, VideoWriter codec, đường dẫn output.

