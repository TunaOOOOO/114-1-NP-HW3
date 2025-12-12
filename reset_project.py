import os
import json
import shutil

SERVER_DIR_NAME = 'server'
PLAYER_DIR_NAME = 'player'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_DB_DIR = os.path.join(BASE_DIR, SERVER_DIR_NAME, 'db')
SERVER_UPLOAD_DIR = os.path.join(BASE_DIR, SERVER_DIR_NAME, 'uploaded_games')
PLAYER_DOWNLOAD_DIR = os.path.join(BASE_DIR, PLAYER_DIR_NAME, 'downloads')
INITIAL_USERS = {'dev': {}, 'player': {}}
INITIAL_GAMES = {}
INITIAL_HISTORY = {}

def reset_json_file(file_path, initial_data):
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(initial_data, f, indent=4)
        print(f"[OK] Reset: {os.path.relpath(file_path, BASE_DIR)}")
    except Exception as e:
        print(f"[Error] Failed to reset {os.path.basename(file_path)}: {e}")

def clean_directory(dir_path):
    if os.path.exists(dir_path):
        try:
            shutil.rmtree(dir_path)
            os.makedirs(dir_path)
            print(f"[OK] Cleaned directory: {os.path.relpath(dir_path, BASE_DIR)}")
        except Exception as e:
            print(f"[Error] Failed to clean {os.path.basename(dir_path)}: {e}")
    else:
        try:
            os.makedirs(dir_path, exist_ok=True)
            print(f"[OK] Created directory: {os.path.relpath(dir_path, BASE_DIR)}")
        except Exception as e:
            print(f"[Error] Failed to create {os.path.basename(dir_path)}: {e}")

def main():
    print("========================================")
    print("      RESETTING PROJECT DATA            ")
    print(f"      Root: {BASE_DIR}")
    print("========================================")

    if not os.path.exists(os.path.join(BASE_DIR, SERVER_DIR_NAME)):
        print(f"[Warning] '{SERVER_DIR_NAME}' folder not found in current directory!")
        print("Please make sure this script is in the PROJECT ROOT.")
        return

    confirm = input("Are you sure you want to delete ALL data (DB, Uploads, Downloads)? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return

    print("\n--- 1. Resetting Server Database ---")
    reset_json_file(os.path.join(SERVER_DB_DIR, 'users.json'), INITIAL_USERS)
    reset_json_file(os.path.join(SERVER_DB_DIR, 'games.json'), INITIAL_GAMES)
    reset_json_file(os.path.join(SERVER_DB_DIR, 'play_history.json'), INITIAL_HISTORY)
    print("\n--- 2. Cleaning Server Uploads ---")
    clean_directory(SERVER_UPLOAD_DIR)
    print("\n--- 3. Cleaning Player Downloads ---")
    if os.path.exists(os.path.join(BASE_DIR, PLAYER_DIR_NAME)):
        clean_directory(PLAYER_DOWNLOAD_DIR)
    else:
        print(f"[Info] '{PLAYER_DIR_NAME}' directory not found. Skipping downloads clean.")

    print("\n========================================")
    print("      PROJECT RESET COMPLETE.           ")
    print("========================================")

if __name__ == '__main__':
    main()