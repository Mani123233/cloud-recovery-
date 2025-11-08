from flask import Flask, render_template, request, jsonify, send_from_directory, session, redirect, url_for
import os
import shutil
import logging
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change this in production

UPLOAD_FOLDER = 'uploads'
BACKUP_FOLDER = 'cloud_backup'

# Create folders if they don't exist
for folder in [UPLOAD_FOLDER, BACKUP_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# Set up logging
logging.basicConfig(filename='app.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

def cleanup_old_files():
    """Automatically delete files older than 7 days (extended for cloud storage)"""
    now = datetime.now()
    for filename in os.listdir(UPLOAD_FOLDER):
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.isfile(file_path):
            file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
            if now - file_time > timedelta(days=7):
                os.remove(file_path)
                print(f"File expired and removed: {filename}")
                logging.info(f"File expired and removed: {filename}")

@app.route('/')
def index():
    cleanup_old_files()  # Clean up on each visit
    return render_template('dashboard.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return "❌ No file part in the request."
        file = request.files['file']
        if file.filename == '':
            return "❌ No file selected."
        if file:
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            backup_path = os.path.join(BACKUP_FOLDER, file.filename)

            # Save file
            file.save(file_path)
            # Create cloud backup copy
            shutil.copy(file_path, backup_path)

            logging.info(f"File '{file.filename}' uploaded and backed up successfully.")
            return f"✅ File '{file.filename}' uploaded successfully and backup created in cloud!"
        return "❌ Please select a file."
    except Exception as e:
        logging.error(f"Error uploading file: {str(e)}")
        return f"❌ Error uploading file: {str(e)}"

@app.route('/recover', methods=['POST'])
def recover_file():
    try:
        filename = request.form['filename']
        backup_path = os.path.join(BACKUP_FOLDER, filename)
        restore_path = os.path.join(UPLOAD_FOLDER, filename)

        if os.path.exists(backup_path):
            shutil.copy(backup_path, restore_path)
            logging.info(f"File '{filename}' recovered from backup.")
            return f"♻️ File '{filename}' successfully recovered from cloud backup!"
        else:
            return f"⚠️ No backup found for '{filename}'"
    except Exception as e:
        logging.error(f"Error recovering file: {str(e)}")
        return f"❌ Error recovering file: {str(e)}"

@app.route('/files')
def list_files():
    try:
        files = []
        for filename in os.listdir(UPLOAD_FOLDER):
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(file_path):
                file_size = os.path.getsize(file_path)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                files.append({
                    "name": filename,
                    "size": file_size,
                    "uploaded": file_time.strftime("%Y-%m-%d %H:%M:%S")
                })
        return jsonify(files)
    except Exception as e:
        logging.error(f"Error listing files: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/download/<filename>')
def download_file(filename):
    try:
        if os.path.exists(os.path.join(UPLOAD_FOLDER, filename)):
            return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)
        else:
            return "❌ File not found.", 404
    except Exception as e:
        logging.error(f"Error downloading file: {str(e)}")
        return f"❌ Error downloading file: {str(e)}", 500

@app.route('/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    try:
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(file_path):
            os.remove(file_path)
            logging.info(f"File '{filename}' deleted successfully.")
            return jsonify({"message": f"✅ File '{filename}' deleted successfully!", "success": True})
        else:
            return jsonify({"message": "❌ File not found.", "success": False}), 404
    except Exception as e:
        logging.error(f"Error deleting file: {str(e)}")
        return jsonify({"message": f"❌ Error deleting file: {str(e)}", "success": False}), 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        # Simple authentication (replace with real auth)
        if username == 'admin' and password == 'password':
            session['user'] = username
            return redirect(url_for('index'))
        return render_template('login.html', error="❌ Invalid credentials.")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
