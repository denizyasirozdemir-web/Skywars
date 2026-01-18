import socket, json, threading, time

HOST = "0.0.0.0"
PORT = 5555

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((HOST, PORT))
sock.setblocking(True)

print("SERVER AÇILDI")

players = {}        # pid -> {pos, hp}
addr_to_id = {}     # addr -> pid
id_to_addr = {}     # pid -> addr
next_id = 1

lock = threading.Lock()
TICK_RATE = 0.05


def receive():
    global next_id

    while True:
        try:
            data, addr = sock.recvfrom(4096)
            msg = json.loads(data.decode())
        except:
            continue

        with lock:
            # --- YENİ OYUNCU ---
            if addr not in addr_to_id:
                pid = str(next_id)
                next_id += 1

                addr_to_id[addr] = pid
                id_to_addr[pid] = addr
                players[pid] = {
                    "pos": [0, 3, 0],
                    "hp": 100
                }

                print("OYUNCU BAĞLANDI ID:", pid)

            pid = addr_to_id[addr]

            # --- POZİSYON GÜNCELLE ---
            if msg["type"] == "update":
                players[pid]["pos"] = msg["pos"]

            # --- HASAR ---
            elif msg["type"] == "damage":
                target_id = msg["target_id"]
                amount = msg["amount"]

                if target_id in players:
                    players[target_id]["hp"] -= amount
                    if players[target_id]["hp"] < 0:
                        players[target_id]["hp"] = 0

                    print(f"HASAR: {pid} -> {target_id} | HP:",
                          players[target_id]["hp"])


def broadcast():
    while True:
        time.sleep(TICK_RATE)

        with lock:
            for pid, addr in id_to_addr.items():
                packet = {
                    "you": pid,
                    "players": players
                }

                try:
                    sock.sendto(json.dumps(packet).encode(), addr)
                except:
                    pass


threading.Thread(target=receive, daemon=True).start()
threading.Thread(target=broadcast, daemon=True).start()

while True:
    time.sleep(1)
