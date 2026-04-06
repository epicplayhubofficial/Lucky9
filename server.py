from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import random

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

ranks = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
suits = ["H","D","C","S"]

rooms = {}
game_states = {}

def value(card_rank):
    if card_rank == "A": return 1
    if card_rank in ["10","J","Q","K"]: return 0
    return int(card_rank)

def draw():
    rank = random.choice(ranks)
    suit = random.choice(suits)
    code_rank = "0" if rank == "10" else rank
    return {"rank": rank, "suit": suit, "code": code_rank + suit}

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("join")
def join(data):
    room = data["room"]
    join_room(room)

    if room not in rooms:
        rooms[room] = []

    if len(rooms[room]) >= 2:
        emit("full")
        leave_room(room)
        return

    rooms[room].append(request.sid)

    player = "p1" if len(rooms[room]) == 1 else "p2"
    emit("player_assign", {"player": player})

    if len(rooms[room]) == 2:
        socketio.emit("start", room=room)
    else:
        emit("waiting")

@socketio.on("start_game")
def start_game(data):
    room = data["room"]

    p1 = [draw(), draw()]
    p2 = [draw(), draw()]

    game_states[room] = {
        "p1": p1,
        "p2": p2,
        "p1_done": False,
        "p2_done": False
    }

    socketio.emit("initial_cards", {
        "p1_count": 2,
        "p2_count": 2
    }, room=room)

@socketio.on("hit")
def hit(data):
    room = data["room"]
    player = data["player"]

    game = game_states[room]
    card = draw()
    game[player].append(card)

    socketio.emit("card_drawn", {
        "player": player
    }, room=room)

@socketio.on("fight")
def fight(data):
    room = data["room"]
    player = data["player"]

    game = game_states[room]
    game[player + "_done"] = True

    if game["p1_done"] and game["p2_done"]:
        def score(cards):
            return sum(value(c["rank"]) for c in cards) % 10

        s1 = score(game["p1"])
        s2 = score(game["p2"])

        winner = "Tie"
        if s1 > s2: winner = "Player 1 Wins"
        elif s2 > s1: winner = "Player 2 Wins"

        socketio.emit("reveal", {
            "p1_cards": game["p1"],
            "p2_cards": game["p2"],
            "p1_score": s1,
            "p2_score": s2,
            "winner": winner
        }, room=room)

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
