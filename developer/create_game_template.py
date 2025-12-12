import os
import shutil
import json
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
GAMES_DIR = os.path.join(BASE_DIR, 'games')

def create_template():
    print("=== Game Template Generator ===")
    
    if not os.path.exists(TEMPLATE_DIR):
        print(f"[Error] Template folder not found at: {TEMPLATE_DIR}")
        print("Please create the 'template' folder first.")
        return

    while True:
        game_name = input("Enter new game name (Max 15 chars): ").strip()
        if not game_name:
            continue
        if len(game_name) > 15:
            print(f"Name too long! Please keep it under 15 characters.")
            continue
        if not game_name.isalnum() and '_' not in game_name:
            print("Invalid name. Use alphanumeric characters and underscores only.")
            continue
        
        target_dir = os.path.join(GAMES_DIR, game_name)
        
        if os.path.exists(target_dir):
            print(f"[Error] Game '{game_name}' already exists in games/ folder.")
        else:
            break

    try:
        print(f"Creating game '{game_name}'...")
        shutil.copytree(TEMPLATE_DIR, target_dir)
        
        config_path = os.path.join(target_dir, 'config.json')
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            new_content = content.replace("{{GAME_NAME}}", game_name)
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
                
        print(f"\n[Success] Game project created at: {target_dir}")
        print("Structure:")
        print(f"  - {game_name}/server.py")
        print(f"  - {game_name}/client.py")
        print(f"  - {game_name}/config.json")
        print("\nYou can now start editing the code in 'games/' folder.")

    except Exception as e:
        print(f"[Error] Failed to create template: {e}")

if __name__ == '__main__':
    if not os.path.exists(GAMES_DIR):
        os.makedirs(GAMES_DIR)
    create_template()