from flask import Flask, request, jsonify, send_from_directory
import json
import os
import webbrowser
import threading
import time
import socket
from datetime import datetime, timedelta
from urllib.parse import unquote
import paho.mqtt.client as mqtt

app = Flask(__name__)


# 获取当前目录
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_DIR = os.path.join(CURRENT_DIR, 'database')
PAGES_DIR = os.path.join(CURRENT_DIR, 'pages')
CSS_DIR = os.path.join(CURRENT_DIR, 'css')

# 禁用Flask的缓存
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['TEMPLATES_AUTO_RELOAD'] = True

# 确保必要目录存在
if not os.path.exists(DATABASE_DIR):
    os.makedirs(DATABASE_DIR)
if not os.path.exists(PAGES_DIR):
    os.makedirs(PAGES_DIR)
if not os.path.exists(CSS_DIR):
    os.makedirs(CSS_DIR)

# 辅助函数：获取JSON文件路径
def get_json_file_path(date_str=None):
    """获取JSON文件路径"""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(DATABASE_DIR, f"{date_str}.json")

# 辅助函数：获取前一天的日期字符串
def get_previous_day(date_str):
    """获取前一天的日期字符串"""
    try:
        # 解析日期字符串
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        # 减去一天
        prev_date = date_obj - timedelta(days=1)
        # 格式化为字符串
        return prev_date.strftime("%Y-%m-%d")
    except Exception as e:
        print(f"Error getting previous day: {e}")
        return None

# 辅助函数：查找最近有数据的JSON文件
def find_recent_data_file(target_date_str):
    """查找最近有数据的JSON文件"""
    try:
        target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
        json_files = []
        
        if os.path.exists(DATABASE_DIR):
            for f in os.listdir(DATABASE_DIR):
                if f.endswith('.json'):
                    try:
                        file_date_str = f[:-5]
                        file_date = datetime.strptime(file_date_str, "%Y-%m-%d")
                        if file_date < target_date:
                            file_path = os.path.join(DATABASE_DIR, f)
                            if os.path.getsize(file_path) > 0:
                                with open(file_path, 'r', encoding='utf-8', errors='replace') as file:
                                    data = json.load(file)
                                    if data and len(data) > 0:
                                        json_files.append((file_date, file_path))
                    except:
                        continue
        
        json_files.sort(key=lambda x: x[0], reverse=True)
        if json_files:
            return json_files[0][1]
        return None
    except Exception as e:
        print(f"Error finding recent data file: {e}")
        return None

# 加载JSON数据
def load_json_data(date_str=None):
    """从JSON文件加载数据"""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    
    file_path = get_json_file_path(date_str)
    print(f"Trying to load data from: {file_path}")
    
    if not os.path.exists(file_path):
        print(f"File does not exist: {file_path}")
        
        prev_day = get_previous_day(date_str)
        prev_file_path = get_json_file_path(prev_day) if prev_day else None
        
        if prev_file_path and os.path.exists(prev_file_path) and os.path.getsize(prev_file_path) > 0:
            try:
                with open(prev_file_path, 'r', encoding='utf-8', errors='replace') as f:
                    prev_data = json.load(f)
                    if prev_data and len(prev_data) > 0:
                        print(f"Copying data from previous day: {prev_file_path}")
                        with open(file_path, 'w', encoding='utf-8') as new_f:
                            json.dump(prev_data, new_f, ensure_ascii=False, indent=2)
                        return prev_data
            except Exception as e:
                print(f"Error copying previous day data: {e}")
        
        recent_file = find_recent_data_file(date_str)
        if recent_file:
            try:
                with open(recent_file, 'r', encoding='utf-8', errors='replace') as f:
                    recent_data = json.load(f)
                    if recent_data and len(recent_data) > 0:
                        print(f"Copying data from recent file: {recent_file}")
                        with open(file_path, 'w', encoding='utf-8') as new_f:
                            json.dump(recent_data, new_f, ensure_ascii=False, indent=2)
                        return recent_data
            except Exception as e:
                print(f"Error copying recent data: {e}")
        
        print("Creating empty file")
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump([], f, ensure_ascii=False, indent=2)
            return []
        except Exception as e:
            print(f"Error creating empty file: {e}")
            return []
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            data = json.load(f)
            print(f"Successfully loaded {len(data)} items from JSON file using UTF-8 with error replacement")
            return data
    except Exception as e1:
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                data = json.load(f)
                print(f"Successfully loaded {len(data)} items from JSON file using GBK encoding")
                return data
        except Exception as e2:
            print(f"Error loading JSON data with UTF-8: {e1}")
            print(f"Error loading JSON data with GBK: {e2}")
            return []

# 保存JSON数据
def save_json_data(data, date_str=None):
    """将数据保存到JSON文件"""
    file_path = get_json_file_path(date_str)
    print(f"Trying to save {len(data)} items to: {file_path}")
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        # 使用UTF-8编码保存，确保兼容性
        with open(file_path, 'w', encoding='utf-8', errors='replace') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"Successfully saved {len(data)} items to JSON file")
        return True
    except Exception as e:
        print(f"Error saving JSON data: {e}")
        return False



# 路由：提供HTML文件

@app.route('/')
def index():
    """提供首页HTML文件"""
    return send_from_directory(PAGES_DIR, 'scheduel.html')

# 路由：pages目录
@app.route('/<page_name>.html')
def serve_page(page_name):
    """提供pages目录下的HTML文件"""
    return send_from_directory(PAGES_DIR, f'{page_name}.html')

# 路由：css目录
@app.route('/css/<filename>')
def serve_css(filename):
    """提供css目录下的CSS文件"""
    return send_from_directory(CSS_DIR, filename)

# 路由：加载数据

@app.route('/load-data')
def load_data():
    """从服务器加载数据"""
    date_str = request.args.get('date')
    return jsonify(load_json_data(date_str))

# 路由：保存数据

@app.route('/save-data', methods=['POST'])
def save_data():
    """保存数据到服务器"""
    try:
        # 从请求获取数据
        data = request.get_json()
        if data is None:
            return jsonify({'status': 'error', 'message': 'No data provided'}), 400
        
        # 获取日期参数
        date_str = request.args.get('date')
        
        # 保存到JSON文件
        if save_json_data(data, date_str):
            return jsonify({'status': 'success', 'message': 'Data saved successfully'})
        else:
            return jsonify({'status': 'error', 'message': 'Failed to save data'}), 500
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500



# 路由：提供静态文件

@app.route('/<path:path>')
def static_files(path):
    """提供静态文件"""
    return send_from_directory(CURRENT_DIR, path)

# 文件传输目录
DOWNLOADABLE_DIR = os.path.join(CURRENT_DIR, 'downloadable')

# 确保可下载目录存在
if not os.path.exists(DOWNLOADABLE_DIR):
    os.makedirs(DOWNLOADABLE_DIR)

# 路由：文件上传
@app.route('/upload', methods=['POST'])
def upload_file():
    """处理文件上传 - 直接保存到downloadable文件夹"""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file provided'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No file selected'}), 400
    
    filename = file.filename
    safe_filename = filename.replace('/', '_').replace('\\', '_')
    save_path = os.path.join(DOWNLOADABLE_DIR, safe_filename)
    
    try:
        file.save(save_path)
        print(f"File uploaded to downloadable: {save_path}")
        return jsonify({'status': 'success', 'message': 'File uploaded successfully', 'filename': safe_filename})
    except Exception as e:
        print(f"Error uploading file: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# 路由：支持路径的文件下载
@app.route('/download-file')
def download_file_with_path():
    """下载文件 - 支持子目录路径"""
    
    try:
        path = request.args.get('path', '')
        #将path字符串进行url编码的解码
        path = unquote(path)
        
        if not path:
            return jsonify({'status': 'error', 'message': 'No path provided'}), 400
        
        # 安全检查：移除路径遍历字符
        safe_path = path.replace('..', '').replace('/', os.sep).replace('\\', os.sep)
        full_path = os.path.join(DOWNLOADABLE_DIR, safe_path)
        
        # 安全检查：确保路径在downloadable目录内
        if not full_path.startswith(os.path.abspath(DOWNLOADABLE_DIR)):
            return jsonify({'status': 'error', 'message': 'Invalid path'}), 400
        
        if not os.path.exists(full_path) or not os.path.isfile(full_path):
            return jsonify({'status': 'error', 'message': 'File not found'}), 404
        
        directory = os.path.dirname(full_path)
        filename = os.path.basename(full_path)
        
        return send_from_directory(directory, filename, as_attachment=True)
    
    except Exception as e:
        print(f"Error downloading file: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

# 路由：目录列表（支持子目录浏览）
@app.route('/list-directory')
def list_directory():
    """获取指定目录的文件列表"""
    try:
        path = request.args.get('path', '')
        
        # 安全检查：移除路径遍历字符
        safe_path = path.replace('..', '').replace('/', os.sep).replace('\\', os.sep)
        
        # 构建完整路径
        if safe_path:
            full_path = os.path.join(DOWNLOADABLE_DIR, safe_path)
        else:
            full_path = DOWNLOADABLE_DIR
        
        # 安全检查：确保路径在downloadable目录内
        if not full_path.startswith(os.path.abspath(DOWNLOADABLE_DIR)):
            return jsonify({'status': 'error', 'message': 'Invalid path'}), 400
        
        if not os.path.exists(full_path):
            return jsonify({'status': 'error', 'message': 'Path not found'}), 404
        
        items = []
        for entry in os.listdir(full_path):
            # 跳过隐藏文件
            if entry.startswith('.'):
                continue
            
            entry_path = os.path.join(full_path, entry)
            stat = os.stat(entry_path)
            item_type = 'directory' if os.path.isdir(entry_path) else 'file'
            
            items.append({
                'name': entry,
                'type': item_type,
                'size': stat.st_size if item_type == 'file' else 0,
                'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
            })
        
        # 计算父路径（使用斜杠作为分隔符）
        parent_path = ''
        if safe_path:
            parent_parts = safe_path.split(os.sep)[:-1]
            if parent_parts:
                parent_path = '/'.join(parent_parts)
        
        return jsonify({
            'status': 'success',
            'current_path': path,
            'parent_path': parent_path,
            'items': items
        })
    
    except Exception as e:
        print(f"Error listing directory: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500




import settings

MQTT_BROKER = settings.MQTT_BROKER
MQTT_USERNAME = settings.MQTT_USERNAME
MQTT_PASSWORD = settings.MQTT_PASSWORD
MQTT_PORT = settings.MQTT_PORT
MQTT_PROJECT = settings.MQTT_PROJECT


mqtt_client = mqtt.Client()
mqtt_client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
mqtt_client.loop_start()

@app.route('/send-mqtt', methods=['POST'])
def send_mqtt():
    """发送MQTT消息"""
    try:
        data = request.get_json()
        if data is None:
            return jsonify({'status': 'error', 'message': 'No data provided'}), 400

        message = data.get('message')
        if not message:
            return jsonify({'status': 'error', 'message': 'No message provided'}), 400

        topic = f"{MQTT_USERNAME}/{MQTT_PROJECT}/test"
        result = mqtt_client.publish(topic, message)

        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"MQTT消息已发送: {topic} - {message}")
            return jsonify({'status': 'success', 'message': 'Message sent successfully'})
        else:
            return jsonify({'status': 'error', 'message': 'Failed to send message'}), 500
    except Exception as e:
        print(f"Error sending MQTT: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

def get_local_ip():
    """获取本机局域网IP地址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "127.0.0.1"

# 自动打开浏览器

def open_browser():
    """在Chrome浏览器中打开HTML页面"""
    time.sleep(1)  # 等待服务器启动
    local_ip = get_local_ip()
    url = f'http://{local_ip}:12344/'
    print(f"\n{'='*50}")
    print(f"服务器已启动!")
    print(f"本机访问: http://127.0.0.1:12344/")
    print(f"局域网访问: {url}")
    print(f"{'='*50}\n")
    try:
        # 尝试使用Chrome
        webbrowser.get('chrome').open(url)
    except webbrowser.Error:
        try:
            # 尝试使用默认浏览器
            webbrowser.open(url)
        except Exception as e:
            print(f"无法打开浏览器: {e}")
            print(f"请手动在浏览器中访问: {url}")

if __name__ == '__main__':
    # 启动线程打开浏览器
    threading.Thread(target=open_browser).start()
    # 启动Flask服务器，广播到局域网
    app.run(debug=False, host='0.0.0.0', port=12344)
 