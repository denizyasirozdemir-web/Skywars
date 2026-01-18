from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import socketio # Yeni kütüphane
import math

window.vsync = False
app = Ursina()

# ---------------- NETWORK (SocketIO) ----------------
# Sunucu adresini HTTP protokolü ile belirtiyoruz
SERVER_URL = "https://creatormain.pythonanywhere.com:5555" 

sio = socketio.Client()

# Sunucudan gelen verileri tutacağımız değişkenler
server_data = {"players": {}}
MY_ID = None
other_players = {}

@sio.on('connect')
def on_connect():
    print("Sunucuya bağlanıldı!")

@sio.on('init')
def on_init(data):
    global MY_ID
    MY_ID = data['your_id']
    print(f"ID Atandı: {MY_ID}")

@sio.on('game_update')
def on_game_update(data):
    # Sunucudan sürekli gelen oyuncu listesini güncelle
    server_data["players"] = data['players']

# Bağlantıyı başlat
try:
    sio.connect(SERVER_URL)
except:
    print("Sunucuya bağlanılamadı! Lütfen sunucunun açık olduğundan emin olun.")

# ---------------- PLAYER & UI ----------------
player = FirstPersonController(speed=6, scale=1.5, collider='box', y=3)

max_health = 100
health_bg = Entity(parent=camera.ui, model='quad', scale=(0.4, 0.04), position=(0, -0.45), color=color.black)
health_bar = Entity(parent=camera.ui, model='quad', scale=(0.4, 0.04), position=(0, -0.45), color=color.red)

def update_health(hp):
    health_bar.scale_x = 0.4 * (max(0, hp) / max_health)

death_text = Text(text="ÖLDÜN", scale=3, color=color.red, origin=(0,0), enabled=False)

# ---------------- MAP ----------------
def block(pos, col):
    Entity(model='cube', position=pos, color=col, collider='box')

for x in range(-5, 6):
    for z in range(-5, 6):
        block(Vec3(x, 0, z), color.gray)

# Adalar ve Köprüler (Orijinal kodundaki mantık)
centers = []
r = 20
for i in range(4):
    a = math.radians(i * 90)
    c = Vec3(round(math.cos(a)*r), 0, round(math.sin(a)*r))
    centers.append(c)
    for x in range(-2, 3):
        for z in range(-2, 3):
            block(c + Vec3(x, 0, z), color.lime)

for c in centers:
    d = (Vec3(0,0,0) - c).normalized()
    for i in range(int(distance(c, Vec3(0,0,0)))):
        p = c + d * i
        block(Vec3(round(p.x), 0, round(p.z)), color.brown)

player.position = centers[0] + Vec3(0, 3, 0)

# ---------------- SWORD ----------------
sword = Entity(parent=camera, model='cube', position=(0.6, -0.5, 1), 
               scale=(0.1, 0.1, 0.8), color=color.dark_gray)
sword_default_pos = sword.position
attack_cooldown = 0.4
last_attack_time = 0

def reset_sword():
    sword.animate_position(sword_default_pos, duration=0.1)

# ---------------- INPUT (PVP) ----------------
def input(key):
    global last_attack_time
    if key == 'left mouse down' and not death_text.enabled:
        if time.time() - last_attack_time < attack_cooldown: return
        last_attack_time = time.time()
        
        sword.animate_position(sword_default_pos + Vec3(0, 0, 0.5), duration=0.1)
        invoke(reset_sword, delay=0.15)

        hit = raycast(camera.world_position, camera.forward, distance=3, ignore=[player])
        if hit.hit:
            for pid, ent in other_players.items():
                if hit.entity == ent:
                    # UDP sendto yerine SocketIO emit kullanıyoruz
                    sio.emit('damage', {"target_id": pid, "amount": 25})
                    break

# ---------------- UPDATE ----------------
def update():
    if death_text.enabled or not sio.connected:
        return

    # 1. Pozisyonu Sunucuya Gönder
    sio.emit('update', {"pos": [player.x, player.y, player.z]})

    # 2. Diğer Oyuncuları Görselleştir
    current_players = server_data.get("players", {})
    
    # Yeni gelenleri ekle veya mevcutları güncelle
    for pid, pdata in current_players.items():
        # Sunucudaki SID ile bizim ID'miz aynı mı (Kendi pdata'mızdan ID kontrolü)
        if MY_ID and pdata.get("id") == MY_ID:
            # Kendi canımızı güncelle
            update_health(pdata["hp"])
            if pdata["hp"] <= 0:
                death_text.enabled = True
                player.disable()
            continue

        # Diğer oyuncular
        if pid not in other_players:
            other_players[pid] = Entity(model='cube', scale=(1, 2, 1), color=color.azure, collider="box")
        
        other_players[pid].position = Vec3(*pdata["pos"])

    # 3. Ayrılan Oyuncuları Sil
    to_delete = [pid for pid in other_players if pid not in current_players]
    for pid in to_delete:
        destroy(other_players[pid])
        del other_players[pid]

    if player.y < -15:
        death_text.enabled = True
        player.disable()

Sky()
app.run()