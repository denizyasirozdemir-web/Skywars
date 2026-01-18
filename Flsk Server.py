from flask import Flask, request
from flask_socketio import SocketIO, emit
import threading
import time

app = Flask(__name__)
# cors_allowed_origins="*" farklı portlardan veya domainlerden erişim için gereklidir
socketio = SocketIO(app, cors_allowed_origins="*")

# Oyun Durumu
players = {}        # sid -> {id, pos, hp}
next_id = 1
lock = threading.Lock()
TICK_RATE = 0.05

def broadcast_loop():
    """Arka planda tüm oyunculara sürekli durum bilgisi gönderir (TICK)."""
    while True:
        socketio.sleep(TICK_RATE)
        with lock:
            if players:
                # Tüm bağlı istemcilere oyuncu listesini gönder
                socketio.emit('game_update', {'players': players})

@socketio.on('connect')
def handle_connect():
    global next_id
    sid = request.sid # Her bağlantı için eşsiz session ID
    
    with lock:
        pid = str(next_id)
        next_id += 1
        players[sid] = {
            "id": pid,
            "pos": [0, 3, 0],
            "hp": 100
        }
        print(f"OYUNCU BAĞLANDI | ID: {pid} | SID: {sid}")
        
        # Oyuncuya kendi ID'sini bildir
        emit('init', {'your_id': pid})

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    with lock:
        if sid in players:
            print(f"OYUNCU AYRILDI | ID: {players[sid]['id']}")
            del players[sid]

@socketio.on('update')
def handle_update(msg):
    """Pozisyon güncelleme mesajı"""
    sid = request.sid
    with lock:
        if sid in players:
            players[sid]["pos"] = msg.get("pos", [0, 0, 0])

@socketio.on('damage')
def handle_damage(msg):
    """Hasar mesajı"""
    target_id = str(msg.get("target_id"))
    amount = msg.get("amount", 0)

    with lock:
        # target_id'ye sahip oyuncuyu bul
        for sid, data in players.items():
            if data["id"] == target_id:
                data["hp"] -= amount
                if data["hp"] < 0: data["hp"] = 0
                print(f"HASAR: {target_id} yeni HP: {data['hp']}")
                break

if __name__ == '__main__':
    # Arka plan thread'ini başlat
    socketio.start_background_task(broadcast_loop)
    # Sunucuyu çalıştır
    socketio.run(app, host="0.0.0.0", port=5555, debug=False)