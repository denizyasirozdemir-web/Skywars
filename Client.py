from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import socket, json, math
window.vsync = False
app = Ursina()

#https://creatormain.pythonanywhere.com/

# ---------------- NETWORK ----------------
SERVER_IP = "192.168.68.60"
SERVER_PORT = 5555

client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
client.setblocking(False)

client.sendto(json.dumps({"type": "join"}).encode(), (SERVER_IP, SERVER_PORT))

server_data = {"players": {}, "you": None}
other_players = {}

# ---------------- PLAYER ----------------
player = FirstPersonController(
    speed=6
)
player.scale = 1.5
player.collider = 'box'
player.y = 3

# ---------------- HEALTH UI ----------------
max_health = 100
health = 100

health_bg = Entity(
    parent=camera.ui,
    model='quad',
    scale=(0.4, 0.04),
    position=(0, -0.45),
    color=color.black
)

health_bar = Entity(
    parent=camera.ui,
    model='quad',
    scale=(0.4, 0.04),
    position=(0, -0.45),
    color=color.red
)

def update_health(hp):
    health_bar.scale_x = 0.4 * (hp / max_health)

death_text = Text(
    text="ÖLDÜN",
    scale=3,
    color=color.red,
    origin=(0,0),
    enabled=False
)

# ---------------- MAP ----------------
def block(pos, col):
    Entity(model='cube', position=pos, color=col, collider='box')

# orta platform
for x in range(-5, 6):
    for z in range(-5, 6):
        block(Vec3(x, 0, z), color.gray)

# adalar
centers = []
r = 20
for i in range(4):
    a = math.radians(i * 90)
    cx, cz = round(math.cos(a) * r), round(math.sin(a) * r)
    c = Vec3(cx, 0, cz)
    centers.append(c)

    for x in range(-2, 3):
        for z in range(-2, 3):
            block(Vec3(cx + x, 0, cz + z), color.lime)

# köprüler
for c in centers:
    d = (Vec3(0,0,0) - c).normalized()
    for i in range(int(distance(c, Vec3(0,0,0)))):
        p = c + d * i
        block(Vec3(round(p.x), 0, round(p.z)), color.brown)

player.position = centers[0] + Vec3(0, 3, 0)

# ---------------- SWORD ----------------
attack_cooldown = 0.4
last_attack_time = 0


sword = Entity(
    parent=camera,
    model='sword.obj',
    position=(0.6, 0.5, 1),
    rotation=(180, 0, 0),
    color=color.dark_gray,
    scale=(0.5, 0.5, 0.5)
)

sword_default_pos = sword.position
sword_default_rot = sword.rotation

def reset_sword():
    sword.animate_position(
        sword_default_pos,
        duration=0.12,
        curve=curve.in_out_quad
    )
    sword.animate_rotation(
        sword_default_rot,
        duration=0.12,
        curve=curve.in_out_quad
    )


# ---------------- INPUT (PVP) ----------------
def input(key):
    global last_attack_time

    if key == 'left mouse down' and not death_text.enabled:
        if time.time() - last_attack_time < attack_cooldown:
            return

        last_attack_time = time.time()

        # KILIÇ ANİMASYONU
        sword.animate_position(
            sword_default_pos + Vec3(-0.2, 0.2, -0.3),
            duration=0.08,
            curve=curve.out_quad
        )
        sword.animate_rotation(
            sword_default_rot + Vec3(-70, 0, -30),
            duration=0.08,
            curve=curve.out_quad
        )

        invoke(reset_sword, delay=0.1)

        # VURMA (raycast)
        hit = raycast(
            camera.world_position,
            camera.forward,
            distance=3,
            ignore=[player]
        )

        if hit.hit:
            for pid, ent in other_players.items():
                if hit.entity == ent:
                    client.sendto(json.dumps({
                        "type": "damage",
                        "target_id": pid,
                        "amount": 25
                    }).encode(), (SERVER_IP, SERVER_PORT))
                    break

# ---------------- UPDATE ----------------
def update():
    if death_text.enabled:
        return

    # pozisyon gönder
    client.sendto(json.dumps({
        "type": "update",
        "pos": [player.x, player.y, player.z]
    }).encode(), (SERVER_IP, SERVER_PORT))

    # serverdan veri al
    try:
        data, _ = client.recvfrom(8192)
        server_data.update(json.loads(data.decode()))
    except:
        pass

    MY_ID = server_data.get("you")

    # diğer oyuncular
    for pid, pdata in server_data.get("players", {}).items():
        if pid == MY_ID:
            continue

        if pid not in other_players:
            other_players[pid] = Entity(
                model='cube',
                scale=1.5,
                color=color.azure,
                collider="box"   # ÇOK ÖNEMLİ
            )

        other_players[pid].position = Vec3(*pdata["pos"])

    # kendi canın
    if MY_ID and MY_ID in server_data["players"]:
        hp = server_data["players"][MY_ID]["hp"]
        update_health(hp)

        if hp <= 0:
            death_text.enabled = True
            player.disable()

    if player.y < -10:
        death_text.enabled = True
        player.disable()

Sky()
app.run()
