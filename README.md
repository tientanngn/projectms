# Project Management Tool

Hệ thống quản lý dự án và nhiệm vụ với cập nhật thời gian thực, được xây dựng bằng Python Flask (backend) và HTML/CSS/JavaScript (frontend).

## 📌 Tính Năng Chính

### 1. Xác Thực Người Dùng
- Đăng ký tài khoản mới
- Đăng nhập/Đăng xuất
- Quản lý profile người dùng

### 2. Quản Lý Dự Án
- Tạo, chỉnh sửa, xóa dự án
- Trạng thái dự án: **Public** (công khai) hoặc **Private** (riêng tư)
- Phân quyền thành viên: **Admin** (cao nhất), **Lead** (trưởng dự án), **Member** (thành viên)
- Mời/loại bỏ thành viên tham gia dự án
- **Thanh tiến độ dự án**: Hiển thị % hoàn thành, % đang tiến hành, % chưa làm (cập nhật real-time)

### 3. Quản Lý Nhiệm Vụ (Tasks)
- CRUD đầy đủ cho tasks
- Mỗi task phải thuộc về một dự án
- Trạng thái: To Do, In Progress, Review, Done
- Mức độ ưu tiên: Low, Medium, High, Urgent
- Ngày hết hạn (Due Date)
- Gán nhiều người thực hiện (multi-assignee)
- **Kanban Board**: Kéo thả tasks giữa các cột, cập nhật real-time

### 4. Giao Diện Kanban Board
- 3 cột: To Do, In Progress, Done
- Drag & drop tasks giữa các cột
- Auto-save khi di chuyển task
- Hiển thị thông tin task: Title, Priority, Due Date, Assignees
- Click vào task để xem/chỉnh sửa chi tiết

### 5. Trang My Tasks
- Xem tất cả tasks được gán cho bạn
- Bộ lọc: Overdue, Due Today, Due Soon, Completed
- Tự động nhóm theo due date

### 6. Hệ Thống Thông Báo (Notifications)
- Thông báo real-time qua WebSocket
- Thông báo khi dự án thay đổi → gửi đến **tất cả thành viên** dự án
- Thông báo khi task thay đổi → gửi đến **tất cả thành viên được tag** trong task
- Notification center với đánh dấu đã đọc

### 7. Activity Log (Nhật Ký Hoạt Động)
- Ghi lại tất cả thay đổi: tạo task, cập nhật task, thay đổi status, gán người, v.v.
- Hiển thị trong Task Detail Modal

### 8. Dashboard
- Thống kê tổng quan: Total Tasks, In Progress, Completed, Due Soon
- Thống kê theo dự án và theo người dùng

### 9. Real-Time Updates
- Cập nhật thời gian thực qua WebSocket (Flask-SocketIO)
- Tự động cập nhật khi có thay đổi từ người dùng khác
- Thanh tiến độ dự án cập nhật real-time khi task thay đổi

## 📁 Cấu Trúc Thư Mục

```
projectms/
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── models.py                 # SQLAlchemy models (User, Project, Task, Notification, ProjectMember, TaskAssignee, ActivityLog)
│   ├── routes.py                 # RESTful API routes (tasks, projects, notifications)
│   ├── auth.py                   # Authentication routes (register, login, logout)
│   ├── socketio_handlers.py      # WebSocket event handlers (real-time updates)
│   ├── tasks.py                  # Celery background tasks
│   ├── config.py                 # Configuration (database, CORS, Celery)
│   ├── migrate_db.py             # Database migration script v1
│   ├── migrate_db_v2.py          # Database migration script v2 (visibility, roles)
│   ├── requirements.txt          # Python dependencies
│   └── instance/
│       └── projectms.db          # SQLite database (tự động tạo)
│
├── frontend/
│   ├── index.html                # Main HTML file (tất cả UI)
│   ├── app.js                    # JavaScript logic (API calls, WebSocket, UI interactions)
│   └── styles.css                # Custom CSS styles
│
└── README.md                     # File này
```

## 🛠️ Hướng Dẫn Cài Đặt và Chạy

### Yêu Cầu Hệ Thống
- Python 3.8 trở lên
- pip (Python package manager)
- Redis (cho Celery - tùy chọn, chỉ cần nếu dùng background jobs)

### Bước 1: Cài Đặt Python Dependencies

#### Trên Ubuntu/Debian:
```bash
# Cài đặt Python và pip (nếu chưa có)
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv

# Tạo virtual environment
cd ~/projectms/backend
python3 -m venv venv

# Kích hoạt virtual environment
source venv/bin/activate

# Cài đặt dependencies
pip install -r requirements.txt
```

#### Trên Windows:
```powershell
# Cài đặt Python từ https://www.python.org/downloads/
# Đảm bảo chọn "Add Python to PATH" khi cài đặt

# Mở Command Prompt hoặc PowerShell
cd C:\path\to\projectms\backend

# Tạo virtual environment
python -m venv venv

# Kích hoạt virtual environment
venv\Scripts\activate

# Cài đặt dependencies
pip install -r requirements.txt
```

### Bước 2: Cài Đặt Redis

#### Trên Ubuntu/Debian:
```bash
sudo apt-get install redis-server
sudo systemctl start redis
sudo systemctl enable redis  # Tự động khởi động khi boot
```

#### Trên Windows:
1. Tải Redis từ: https://github.com/microsoftarchive/redis/releases
2. Giải nén và chạy `redis-server.exe`
3. Hoặc dùng WSL (Windows Subsystem for Linux) và cài đặt như Ubuntu

### Bước 3: Chạy Migration Database (Nếu Cần)

Nếu database đã tồn tại và cần cập nhật schema:

```bash
cd backend
python migrate_db_v2.py
```

### Bước 4: Chạy Ứng Dụng

#### Trên Ubuntu/Debian:
```bash
# Terminal 1: Chạy Flask application
cd ~/projectms/backend
source venv/bin/activate
python app.py

# Terminal 2 (Tùy chọn): Chạy Celery worker (cho background jobs)
cd ~/projectms/backend
source venv/bin/activate
celery -A tasks.celery worker --loglevel=info

# Terminal 3 (Tùy chọn): Chạy Celery beat (cho scheduled tasks)
cd ~/projectms/backend
source venv/bin/activate
celery -A tasks.celery beat --loglevel=info
```

#### Trên Windows:
```powershell
# PowerShell 1: Chạy Flask application
cd C:\path\to\projectms\backend
venv\Scripts\activate
python app.py

# PowerShell 2 (Tùy chọn): Chạy Celery worker
cd C:\path\to\projectms\backend
venv\Scripts\activate
celery -A tasks.celery worker --loglevel=info

# PowerShell 3 (Tùy chọn): Chạy Celery beat
cd C:\path\to\projectms\backend
venv\Scripts\activate
celery -A tasks.celery beat --loglevel=info
```

### Bước 5: Truy Cập Ứng Dụng

Mở trình duyệt và truy cập:
- **URL**: `http://localhost:5000`
- **Frontend**: Tự động được serve từ Flask (static files)

## 📝 Ghi Chú Quan Trọng

1. **Database**: SQLite database sẽ tự động được tạo tại `backend/instance/projectms.db` khi lần đầu chạy ứng dụng.

2. **Redis**: Chỉ cần thiết nếu bạn muốn sử dụng background jobs (Celery). Ứng dụng vẫn chạy được mà không cần Redis cho các tính năng cơ bản.

3. **Port**: Mặc định ứng dụng chạy trên port 5000. Nếu port này đã được sử dụng, bạn có thể thay đổi trong `backend/app.py`.

4. **CORS**: Ứng dụng đã được cấu hình CORS để cho phép frontend kết nối từ bất kỳ origin nào (development mode).

## 🔧 Troubleshooting

### Lỗi: "ModuleNotFoundError: No module named 'flask'"
**Giải pháp**: Đảm bảo bạn đã kích hoạt virtual environment và cài đặt dependencies:
```bash
source venv/bin/activate  # Ubuntu
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

### Lỗi: "Database locked" hoặc "no such column"
**Giải pháp**: Chạy migration script:
```bash
cd backend
python migrate_db_v2.py
```

### Lỗi: "Redis connection refused"
**Giải pháp**: 
- Kiểm tra Redis đang chạy: `redis-cli ping` (nên trả về PONG)
- Hoặc tắt Celery nếu không cần background jobs

### Lỗi: "CORS header missing"
**Giải pháp**: Đảm bảo backend đang chạy và frontend đang truy cập đúng URL `http://localhost:5000`

## 📚 API Endpoints

### Authentication
- `POST /api/register` - Đăng ký
- `POST /api/login` - Đăng nhập
- `POST /api/logout` - Đăng xuất
- `GET /api/current_user` - Lấy thông tin user hiện tại

### Projects
- `GET /api/projects` - Lấy danh sách dự án
- `POST /api/projects` - Tạo dự án mới
- `GET /api/projects/:id` - Lấy chi tiết dự án
- `PUT /api/projects/:id` - Cập nhật dự án
- `DELETE /api/projects/:id` - Xóa dự án
- `GET /api/projects/:id/tasks` - Lấy tasks của dự án
- `GET /api/projects/:id/stats` - Lấy thống kê dự án
- `GET /api/projects/:id/members` - Lấy danh sách thành viên
- `POST /api/projects/:id/members` - Mời thành viên
- `DELETE /api/projects/:id/members/:user_id` - Loại bỏ thành viên

### Tasks
- `GET /api/tasks` - Lấy danh sách tasks (có filter)
- `POST /api/tasks` - Tạo task mới
- `GET /api/tasks/:id` - Lấy chi tiết task
- `PUT /api/tasks/:id` - Cập nhật task
- `DELETE /api/tasks/:id` - Xóa task
- `PUT /api/tasks/:id/move` - Di chuyển task (thay đổi status)
- `GET /api/my-tasks` - Lấy tasks của user hiện tại

### Notifications
- `GET /api/notifications` - Lấy danh sách thông báo
- `PUT /api/notifications/:id/read` - Đánh dấu đã đọc
- `PUT /api/notifications/read-all` - Đánh dấu tất cả đã đọc

## 🎯 Tính Năng Nổi Bật

- ✅ **Real-time Updates**: Tất cả thay đổi được cập nhật ngay lập tức qua WebSocket
- ✅ **Progress Tracking**: Thanh tiến độ dự án tự động cập nhật khi task thay đổi
- ✅ **Role-Based Access**: Phân quyền Admin/Lead/Member cho từng dự án
- ✅ **Public/Private Projects**: Kiểm soát quyền xem dự án
- ✅ **Multi-Assignee**: Một task có thể gán cho nhiều người
- ✅ **Kanban Board**: Giao diện kéo thả trực quan như Trello/Asana
- ✅ **Smart Notifications**: Thông báo thông minh cho thành viên liên quan

## 📄 License

Dự án này được phát triển cho mục đích học tập và nghiên cứu.
