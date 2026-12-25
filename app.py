import gevent.monkey

gevent.monkey.patch_all()

import os
import json
import random  # シャッフル用に必須です！
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_migrate import Migrate
from flask_socketio import SocketIO, emit, join_room, leave_room
from models import db, User, Card, Deck

# ★作成した効果データベースを読み込む
from card_effects import CARD_EFFECTS_DEF

rooms_data = {}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "nijinana_secret_key")

# クラウド環境のURLを取得（未設定ならローカルのsqliteを使用）
db_uri = os.environ.get("DATABASE_URL", "sqlite:///cards.db")
# SQLAlchemyの仕様に合わせてURLの先頭を修正
if db_uri.startswith("postgres://"):
    db_uri = db_uri.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
migrate = Migrate(app, db)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="gevent")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==========================================
# 画面ルーティング
# ==========================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if "login" in request.form:
            username = request.form.get("username")
            password = request.form.get("password")
            user = User.query.filter_by(username=username).first()
            if user and check_password_hash(user.password_hash, password):
                login_user(user)
                return redirect(url_for("index"))
            flash("ユーザー名かパスワードが間違っています。", "error")
        elif "register" in request.form:
            username = request.form.get("reg_username")
            password = request.form.get("reg_password")
            if User.query.filter_by(username=username).first():
                flash("そのユーザー名は既に使用されています。", "error")
            else:
                hashed_pw = generate_password_hash(password)
                new_user = User(username=username, password_hash=hashed_pw)
                db.session.add(new_user)
                db.session.commit()
                login_user(new_user)
                return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/decks")
@login_required
def decks_view():
    return render_template("decks.html")


@app.route("/deckbuilder")
@login_required
def deckbuilder():
    return render_template("deckbuilder.html")


@app.route("/admin")
def admin():
    return render_template("admin.html")


@app.route("/play")
@login_required
def play():
    return render_template("playroom.html")


# ==========================================
# APIエンドポイント
# ==========================================
@app.route("/api/cards", methods=["GET"])
def get_cards():
    cards = Card.query.all()
    result = []
    for c in cards:
        d = c.to_dict()
        d["tags"] = get_card_tags(c.id)
        result.append(d)
    return jsonify(result)


@app.route("/api/decks", methods=["GET", "POST"])
@login_required
def handle_decks():
    if request.method == "POST":
        data = request.json
        new_deck = Deck(
            name=data["name"], cards=json.dumps(data["cards"]), user_id=current_user.id
        )
        db.session.add(new_deck)
        db.session.commit()
        return jsonify({"status": "success", "deck_id": new_deck.id}), 201

    if request.method == "GET":
        decks = Deck.query.filter_by(user_id=current_user.id).all()
        return jsonify([d.to_dict() for d in decks])


@app.route("/api/decks/<int:deck_id>", methods=["PUT", "DELETE"])
@login_required
def handle_single_deck(deck_id):
    deck = Deck.query.get_or_404(deck_id)
    if deck.user_id != current_user.id:
        return jsonify({"error": "権限がありません"}), 403

    if request.method == "DELETE":
        db.session.delete(deck)
        db.session.commit()
        return jsonify({"status": "success"})

    if request.method == "PUT":
        data = request.json
        deck.name = data["name"]
        deck.cards = json.dumps(data["cards"])
        db.session.commit()
        return jsonify({"status": "success"})


# ==========================================
# カード情報ヘルパー（cards.json 直接読み込み）
# ==========================================
_cards_json_cache = None


def load_cards_json_info():
    """cards.json を {id: エントリ} で返す（tags 判定用。Card DB には tags が無いため）。"""
    global _cards_json_cache
    if _cards_json_cache is not None:
        return _cards_json_cache
    _cards_json_cache = {}
    for path in [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards.json"),
        "cards.json",
    ]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for c in json.load(f):
                    _cards_json_cache[c.get("id")] = c
            break
    return _cards_json_cache


def get_card_tags(card_id):
    info = load_cards_json_info().get(card_id)
    return info.get("tags", []) if info else []


def card_info(card_id):
    """cards.json と DB を統合したカード情報 dict を返す。"""
    info = dict(load_cards_json_info().get(card_id, {}))
    if not info.get("name"):
        c = Card.query.get(card_id)
        if c is not None:
            info.update(
                {
                    "id": c.id,
                    "name": c.name,
                    "type": c.type,
                    "class": c.card_class,
                    "level": c.level,
                    "power": c.power,
                    "color": c.color,
                    "is_iris_one": c.is_iris_one,
                }
            )
    info.setdefault("tags", [])
    return info


def parse_card_colors(card):
    if card is None or not getattr(card, "color", None):
        return []
    return [c for c in card.color.replace(" ", "").split(",") if c]


ALL_COLORS = ["RED", "ORANGE", "YELLOW", "GREEN", "LIGHTBLUE", "BLUE", "PURPLE"]


def liver_colors(game, sid, idx):
    """ライバーが現在持つ色（全色得ている場合は7色）。"""
    liver = game["board"][sid]["livers"][idx]
    if liver.get("all_colors"):
        return list(ALL_COLORS)
    return [
        c
        for c in (card_info(liver["id"]).get("color") or "").replace(" ", "").split(",")
        if c
    ]


def card_level(card_id, in_deck=False):
    """カードのLv。NJ-BP01-048 はデッキではLv3として扱う。"""
    if in_deck and card_id == "NJ-BP01-048":
        return 3
    lv = card_info(card_id).get("level")
    return lv if lv is not None else 0


def effective_power(game, sid, idx):
    """常時効果（NJ-BP01-100/101/106）を含む実効パワー。"""
    board = game["board"][sid]
    liver = board["livers"][idx]
    power = (card_info(liver["id"]).get("power") or 0) + liver.get("temp_power", 0)
    turn_sid = game.get("turn_player_sid")
    for j, other in enumerate(board["livers"]):
        if other["id"] == "NJ-BP01-100" and j != idx and turn_sid == sid:
            power += 1000
        if (
            other["id"] == "NJ-BP01-106"
            and j != idx
            and turn_sid != sid
            and other.get("state") == "rest"
            and "#特異性" in get_card_tags(liver["id"])
            and card_info(liver["id"]).get("name") != "獅子堂あかり"
        ):
            power += 1000
    if liver["id"] == "NJ-BP01-101":
        for j, other in enumerate(board["livers"]):
            if (
                j != idx
                and card_level(other["id"]) >= 3
                and "#特異性" in get_card_tags(other["id"])
            ):
                power += 2000
                break
    return power


def matches_filter(card_id, filt, source_card_id=None):
    """候補フィルタ判定。filt のキーは任意の組み合わせ。"""
    if not filt:
        return True
    info = card_info(card_id)
    tags = info.get("tags", [])
    if "event_or_name" in filt:
        if not (
            info.get("type") == "EVENT"
            or (info.get("type") == "LIVER" and info.get("name") == filt["event_or_name"])
        ):
            return False
    if "name" in filt and info.get("name") != filt["name"]:
        return False
    if "names" in filt and info.get("name") not in filt["names"]:
        return False
    if "exclude_name" in filt and info.get("name") == filt["exclude_name"]:
        return False
    if "type" in filt and info.get("type") != filt["type"]:
        return False
    if "tag" in filt and filt["tag"] not in tags:
        return False
    if "tags_any" in filt and not any(t in tags for t in filt["tags_any"]):
        return False
    if filt.get("same_tag_as_source") and source_card_id:
        if not set(tags) & set(get_card_tags(source_card_id)):
            return False
    lv = card_level(card_id)
    if "max_level" in filt and lv > filt["max_level"]:
        return False
    if "min_level" in filt and lv < filt["min_level"]:
        return False
    if "level_exact" in filt and lv != filt["level_exact"]:
        return False
    if "levels" in filt and lv not in filt["levels"]:
        return False
    return True


def conditions_to_filter(conds):
    """既存の condition_* キーをフィルタ形式に変換する。"""
    filt = {}
    if conds.get("condition_tag"):
        filt["tag"] = conds["condition_tag"]
    if conds.get("condition_name"):
        filt["name"] = conds["condition_name"]
    if conds.get("condition_card_type"):
        filt["type"] = conds["condition_card_type"]
    if conds.get("condition_max_level") is not None:
        filt["max_level"] = conds["condition_max_level"]
    if conds.get("condition_min_level") is not None:
        filt["min_level"] = conds["condition_min_level"]
    if conds.get("condition_level_exact") is not None:
        filt["level_exact"] = conds["condition_level_exact"]
    if conds.get("condition_levels"):
        filt["levels"] = conds["condition_levels"]
    if conds.get("condition_same_tags_as_self"):
        filt["same_tag_as_source"] = True
    if conds.get("exclude_name"):
        filt["exclude_name"] = conds["exclude_name"]
    return filt


def rainbow_count(board):
    return sum(1 for c in board["color_zone"] if c["is_rainbow"])


def opp_sid_of(room_id, sid):
    return [s for s in rooms_data[room_id]["players"].keys() if s != sid][0]


# ==========================================
# ★エフェクト・チェーン処理エンジン
# ==========================================
def enqueue_effects(
    room_id, sid, effects, card_name="", source_liver_idx=None,
    source_card_id=None, context=None,
):
    """効果の発動単位をキューに積み、処理中でなければ開始する。"""
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    if not effects:
        return
    game = rooms_data[room_id]["game"]
    game.setdefault("effect_queue", []).append(
        {
            "player_sid": sid,
            "card_name": card_name,
            "effects_queue": [dict(e) for e in effects],
            "source_liver_idx": source_liver_idx,
            "source_card_id": source_card_id,
            "context": dict(context or {}),
        }
    )
    if not game.get("pending_action") and not game.get("pending_defense"):
        process_pending_effects(room_id)


def _start_next_activation(room_id):
    game = rooms_data[room_id]["game"]
    queue = game.get("effect_queue", [])
    if not queue:
        game["pending_action"] = None
        return False
    game["pending_action"] = queue.pop(0)
    return True


def process_pending_effects(room_id, advance=False):
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    if game.get("pending_defense"):
        return
    pending = game.get("pending_action")
    if pending and pending.get("awaiting_input"):
        # 対象選択の入力待ち。解決/キャンセル時(advance=True)以外は進めない
        if not advance:
            return
        pending["awaiting_input"] = False
        pending.pop("type", None)
        pending.pop("effect_type", None)
        pending.pop("candidates", None)
        pending.pop("conditions", None)
    if not pending or not pending.get("effects_queue"):
        if not _start_next_activation(room_id):
            return
        pending = game["pending_action"]
        if not pending.get("effects_queue"):
            game["pending_action"] = None
            process_pending_effects(room_id)
            return

    sid = pending["player_sid"]
    next_effect = pending["effects_queue"].pop(0)
    if (
        next_effect.get("bonus_rainbow_min") is not None
        and next_effect.get("bonus_spawn_count")
        and rainbow_count(game["board"][sid]) >= next_effect["bonus_rainbow_min"]
    ):
        pending.setdefault("context", {})["spawns_left"] = next_effect[
            "bonus_spawn_count"
        ]
    # 条件不成立の効果は不発として次へ
    if next_effect.get("condition_my_log_20_plus") and len(
        game["board"][sid]["log"]
    ) < 20:
        process_pending_effects(room_id)
        return
    if next_effect.get("condition_my_log_has_names"):
        log_names = {
            card_info(cid).get("name")
            for cid in game["board"][sid]["log"]
            if card_info(cid).get("type") == "LIVER"
        }
        if not set(next_effect["condition_my_log_has_names"]) <= log_names:
            process_pending_effects(room_id)
            return
    if next_effect.get("condition_field_names_any"):
        field_names = {
            card_info(l["id"]).get("name")
            for l in game["board"][sid]["livers"]
        }
        if not field_names & set(next_effect["condition_field_names_any"]):
            process_pending_effects(room_id)
            return
    # 効果ごとの context をマージ
    if next_effect.get("context"):
        pending.setdefault("context", {}).update(next_effect["context"])

    target = next_effect.get("target")
    eff_type = next_effect.get("type")

    # --- 1. 即時処理（対象選択を必要としない全自動処理） ---
    if not target or target in ("self", "win_liver") or next_effect.get("immediate"):
        run_immediate_effect(room_id, pending, next_effect)
        process_pending_effects(room_id)
        return

    # --- 2. 候補選択（candidate_select） ---
    if target == "candidate_select":
        candidates, extra_context = build_candidates(room_id, pending, next_effect)
        pending.setdefault("context", {}).update(extra_context)
        if not candidates:
            # 候補が無ければこの効果は不発として次へ
            process_pending_effects(room_id)
            return
        pending.update(
            {
                "awaiting_input": True,
                "type": "candidate_select",
                "effect_type": eff_type,
                "value": next_effect.get("value", 0),
                "message": next_effect.get("message", "対象を選んでください"),
                "conditions": next_effect,
                "candidates": candidates,
            }
        )
        return

    # --- 3. 対象選択処理（画面にメッセージを出して入力を待つ） ---
    if target in ["my_log_select", "my_hand_select"] and "spawn" in eff_type:
        if len(game["board"][sid]["livers"]) >= 5:
            process_pending_effects(room_id)
            return

    pending.update(
        {
            "awaiting_input": True,
            "type": target,
            "effect_type": eff_type,
            "value": next_effect.get("value", 0),
            "message": next_effect.get("message", "対象を選んでください"),
            "conditions": next_effect,
            "candidates": None,
            "remaining": next_effect.get("select_count", 1),
        }
    )


def build_candidates(room_id, pending, effect):
    """candidate_select の候補リストを現在の盤面から構築する。"""
    game = rooms_data[room_id]["game"]
    sid = pending["player_sid"]
    opp_sid = opp_sid_of(room_id, sid)
    board = game["board"][sid]
    spec = effect.get("candidate_source", {})
    source = spec.get("source")
    filt = spec.get("filter", {})
    source_card_id = pending.get("source_card_id")
    candidates = []
    extra = {}

    def add(zone, idx, card_id, owner=sid, label=None):
        candidates.append(
            {
                "zone": zone,
                "idx": idx,
                "card_id": card_id,
                "owner_sid": owner,
                "label": label or card_info(card_id).get("name", card_id),
            }
        )

    if effect.get("build_options_for") == "own_hidden_colors":
        for i, c in enumerate(board["color_zone"]):
            if not c["is_open"] and not c["is_rainbow"]:
                candidates.append(
                    {"zone": "color", "idx": i, "card_id": None,
                     "owner_sid": sid, "label": c["color"], "value": i}
                )
        return candidates, extra
    if effect.get("build_options_for") == "controller_hidden_colors":
        controller_sid = pending.get("context", {}).get("controller_sid", sid)
        for i, c in enumerate(game["board"][controller_sid]["color_zone"]):
            if not c["is_open"] and not c["is_rainbow"]:
                candidates.append(
                    {"zone": "color", "idx": i, "card_id": None,
                     "owner_sid": controller_sid, "label": c["color"], "value": i}
                )
        return candidates, extra
    if source == "confirm":
        for opt in spec.get("options", []):
            candidates.append(
                {"zone": "confirm", "idx": None, "card_id": None,
                 "owner_sid": sid, "label": opt["label"], "value": opt["value"]}
            )
    elif source == "colors":
        color_labels = {
            "RED": "赤", "ORANGE": "橙", "YELLOW": "黄", "GREEN": "緑",
            "LIGHTBLUE": "青", "BLUE": "藍", "PURPLE": "紫",
        }
        for c in ALL_COLORS:
            candidates.append(
                {"zone": "color", "idx": None, "card_id": None,
                 "owner_sid": sid, "label": color_labels[c], "value": c}
            )
    elif source == "deck_top":
        amount = spec.get("amount", 3)
        top = board["deck"][:amount]
        extra["deck_top_ids"] = list(top)
        for i, cid in enumerate(top):
            if matches_filter(cid, filt, source_card_id):
                add("deck_top", i, cid)
    elif source == "deck_search":
        for i, cid in enumerate(board["deck"]):
            if matches_filter(cid, filt, source_card_id):
                add("deck", i, cid)
    elif source in ("log", "hand", "set_zone"):
        zone_key = {"log": "log", "hand": "hand", "set_zone": "set_zone"}[source]
        for i, cid in enumerate(board[zone_key]):
            if matches_filter(cid, filt, source_card_id):
                add(zone_key, i, cid)
    elif source == "hand_or_set":
        for i, cid in enumerate(board["hand"]):
            if matches_filter(cid, filt, source_card_id):
                add("hand", i, cid, label=f"手札: {card_info(cid).get('name', cid)}")
        for i, cid in enumerate(board["set_zone"]):
            if matches_filter(cid, filt, source_card_id):
                add("set_zone", i, cid,
                    label=f"セット: {card_info(cid).get('name', cid)}")
    elif source == "any_liver":
        for owner in (sid, opp_sid):
            for i, liver in enumerate(game["board"][owner]["livers"]):
                if matches_filter(liver["id"], filt, source_card_id):
                    who = "自分" if owner == sid else "相手"
                    add("livers", i, liver["id"], owner=owner,
                        label=f"{who}: {card_info(liver['id']).get('name', liver['id'])}")
    return candidates, extra


# ==========================================
# ==========================================
# 即時効果の実行
# ==========================================
def _source_liver(game, pending):
    """pending の発生源ライバー (board, idx, liver) を返す。無ければ (None,)*3。"""
    sid = pending["player_sid"]
    idx = pending.get("source_liver_idx")
    board = game["board"][sid]
    if idx is not None and 0 <= idx < len(board["livers"]):
        # 発生源カードIDが分かる場合は一致確認（盤面変化対策）
        src_id = pending.get("source_card_id")
        if src_id is None or board["livers"][idx]["id"] == src_id:
            return board, idx, board["livers"][idx]
    # IDで探し直す
    src_id = pending.get("source_card_id")
    if src_id:
        for i, liver in enumerate(board["livers"]):
            if liver["id"] == src_id:
                return board, i, liver
    return None, None, None


def spawn_liver(room_id, sid, card_id, state="stand"):
    """ライバーを登場させ、登場時効果をキューに積む。登場できたら idx を返す。"""
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    if len(board["livers"]) >= 5:
        return None
    board["livers"].append({"id": card_id, "state": state, "temp_power": 0})
    idx = len(board["livers"]) - 1
    on_play = [
        e for e in CARD_EFFECTS_DEF.get(card_id, []) if e.get("trigger") == "on_play"
    ]
    if on_play:
        enqueue_effects(
            room_id, sid, on_play,
            card_name=card_info(card_id).get("name", card_id),
            source_liver_idx=idx, source_card_id=card_id,
        )
    # チャンネル等の「自分のライバーが登場した時」(NJ-BP01-122)
    trigger_liver_played(room_id, sid, card_id)
    return idx


def trigger_liver_played(room_id, sid, card_id):
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    sources = []
    if board.get("channel"):
        sources.append(board["channel"])
    sources.extend(board.get("stages", []))
    for src_id in sources:
        for eff in CARD_EFFECTS_DEF.get(src_id, []):
            if eff.get("trigger") != "on_my_liver_played":
                continue
            if eff.get("condition_min_level") is not None and card_level(card_id) < eff["condition_min_level"]:
                continue
            if eff.get("condition_tag") and eff["condition_tag"] not in get_card_tags(card_id):
                continue
            if eff.get("condition_per_turn"):
                key = f"{sid}:{src_id}:on_my_liver_played"
                if key in game.setdefault("used_this_turn", []):
                    continue
                game["used_this_turn"].append(key)
            enqueue_effects(
                room_id, sid, [eff],
                card_name=card_info(src_id).get("name", src_id),
                source_card_id=src_id,
            )


def on_liver_stood(room_id, sid, idx):
    """ライバーがタテになった時の効果 (on_stand) をキューに積む。"""
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    if not (0 <= idx < len(board["livers"])):
        return
    card_id = board["livers"][idx]["id"]
    effects = [
        e for e in CARD_EFFECTS_DEF.get(card_id, []) if e.get("trigger") == "on_stand"
    ]
    for eff in effects:
        target_sid = opp_sid_of(room_id, sid) if eff.get("player") == "opponent" else sid
        enqueue_effects(
            room_id, target_sid, [eff],
            card_name=card_info(card_id).get("name", card_id),
            source_liver_idx=idx if target_sid == sid else None,
            source_card_id=card_id,
        )


def stand_liver(room_id, sid, idx):
    """ヨコ→タテにし、遷移した場合のみ on_stand を発火する。"""
    game = rooms_data[room_id]["game"]
    liver = game["board"][sid]["livers"][idx]
    if liver.get("state") != "stand":
        liver["state"] = "stand"
        on_liver_stood(room_id, sid, idx)


def log_own_liver_by_effect(room_id, sid, idx):
    """自分の効果で自分のライバーをログに置く（NJ-BP01-019/113 の誘発判定付き）。"""
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    removed = board["livers"].pop(idx)
    board["log"].append(removed["id"])
    effects = [
        e
        for e in CARD_EFFECTS_DEF.get(removed["id"], [])
        if e.get("trigger") == "on_logged_by_own_effect"
    ]
    if effects:
        enqueue_effects(
            room_id, sid, effects,
            card_name=card_info(removed["id"]).get("name", removed["id"]),
            source_card_id=removed["id"],
        )
    return removed["id"]


def cast_event_from_log(room_id, sid, log_idx):
    """ログのイベントを発動し、その後デッキの下に置く。"""
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    card_id = board["log"].pop(log_idx)
    effects = [
        e for e in CARD_EFFECTS_DEF.get(card_id, []) if e.get("trigger") == "on_play"
    ]
    effects = effects + [
        {"type": "move_to_deck_bottom", "immediate": True,
         "context": {"move_card_id": card_id}}
    ]
    enqueue_effects(
        room_id, sid, effects,
        card_name=card_info(card_id).get("name", card_id),
        source_card_id=card_id,
    )


def _reveal_top_to_bottom(board, amount):
    """デッキ上 amount 枚を公開扱いで下へ送り、そのIDリストを返す。"""
    top = board["deck"][:amount]
    del board["deck"][:amount]
    board["deck"].extend(top)
    return top


def run_immediate_effect(room_id, pending, effect):
    game = rooms_data[room_id]["game"]
    sid = pending["player_sid"]
    opp_sid = opp_sid_of(room_id, sid)
    board = game["board"][sid]
    opp_board = game["board"][opp_sid]
    eff_type = effect.get("type")
    ctx = pending.setdefault("context", {})

    if eff_type == "draw":
        for _ in range(effect.get("amount", 1)):
            if board["deck"]:
                board["hand"].append(board["deck"].pop(0))
    elif eff_type == "draw_to_5":
        while len(board["hand"]) < 5 and board["deck"]:
            board["hand"].append(board["deck"].pop(0))
    elif eff_type == "open_both_color":
        for s in (sid, opp_sid):
            for c in game["board"][s]["color_zone"]:
                if not c["is_open"] and not c["is_rainbow"]:
                    c["is_open"] = True
                    break
    elif eff_type == "destroy_all_livers":
        for s in (sid, opp_sid):
            survivors = []
            for liver in game["board"][s]["livers"]:
                if s != sid and liver.get("immune_opp_log"):
                    survivors.append(liver)
                else:
                    game["board"][s]["log"].append(liver["id"])
            game["board"][s]["livers"] = survivors
    elif eff_type == "destroy_all_opp_livers":
        survivors = []
        for liver in opp_board["livers"]:
            if liver.get("immune_opp_log"):
                survivors.append(liver)
            else:
                opp_board["log"].append(liver["id"])
        opp_board["livers"] = survivors
    elif eff_type == "deck_to_log":
        for _ in range(effect.get("amount", 1)):
            if board["deck"]:
                board["log"].append(board["deck"].pop(0))
    elif eff_type == "stand_self":
        _, idx, _ = _source_liver(game, pending)
        if idx is not None:
            stand_liver(room_id, sid, idx)
    elif eff_type == "stand_self_and_buff":
        _, idx, liver = _source_liver(game, pending)
        if idx is not None:
            liver["temp_power"] = liver.get("temp_power", 0) + effect.get("value", 0)
            stand_liver(room_id, sid, idx)
    elif eff_type == "buff_self":
        _, idx, liver = _source_liver(game, pending)
        if liver is not None:
            liver["temp_power"] = liver.get("temp_power", 0) + effect.get("value", 0)
            if effect.get("immune_opp_log"):
                liver["immune_opp_log"] = True
    elif eff_type == "gain_all_colors_this_turn":
        _, idx, liver = _source_liver(game, pending)
        if liver is not None:
            liver["all_colors"] = True
    elif eff_type == "sp_call_self":
        _, idx, liver = _source_liver(game, pending)
        if liver is not None:
            do_sp_call(game, sid, opp_sid, Card.query.get(liver["id"]))
    elif eff_type == "move_to_deck_bottom":
        cid = ctx.get("move_card_id")
        if cid:
            board["deck"].append(cid)
    elif eff_type == "shuffle_deck_top_to_log_spawn_or_cast":
        # NJ-BP01-055「霊の導き」
        random.shuffle(board["deck"])
        if board["deck"]:
            top_id = board["deck"].pop(0)
            board["log"].append(top_id)
            info = card_info(top_id)
            if info.get("type") == "LIVER" and info.get("name") == "椎名唯華":
                if len(board["livers"]) < 5:
                    board["log"].remove(top_id)
                    spawn_liver(room_id, sid, top_id)
            elif info.get("type") == "EVENT" and "#ゲーマー" in info.get("tags", []):
                cast_event_from_log(room_id, sid, board["log"].index(top_id))
    elif eff_type == "deck_top_to_log_check":
        # デッキ上1枚をログへ。条件次第で登場/発動/手札へ (043/115/122/092等)
        if effect.get("shuffle"):
            random.shuffle(board["deck"])
        if board["deck"]:
            top_id = board["deck"].pop(0)
            board["log"].append(top_id)
            info = card_info(top_id)
            handled = False
            spawn_filt = effect.get("spawn_filter")
            if spawn_filt and matches_filter(top_id, spawn_filt, pending.get("source_card_id")):
                # 092: Lvが「デッキ下に置いたライバー+1」条件
                need_lv = ctx.get("spawn_level_exact")
                if need_lv is None or card_level(top_id) == need_lv:
                    if len(board["livers"]) < 5:
                        board["log"].remove(top_id)
                        spawn_liver(room_id, sid, top_id,
                                    state=effect.get("spawn_state", "stand"))
                        handled = True
            if not handled and effect.get("cast_event_tag"):
                if info.get("type") == "EVENT" and effect["cast_event_tag"] in info.get("tags", []):
                    cast_event_from_log(room_id, sid, board["log"].index(top_id))
                    handled = True
            if not handled and effect.get("to_hand_filter"):
                if matches_filter(top_id, effect["to_hand_filter"], pending.get("source_card_id")):
                    if effect.get("to_hand_optional"):
                        enqueue_effects(
                            room_id, sid,
                            [{
                                "target": "candidate_select",
                                "type": "confirm_to_hand_from_log",
                                "candidate_source": {
                                    "source": "confirm",
                                    "options": [
                                        {"label": "手札に加える", "value": "yes"},
                                        {"label": "加えない", "value": "no"},
                                    ],
                                },
                                "message": f"「{info.get('name')}」を手札に加えますか？",
                                "context": {"confirm_card_id": top_id},
                            }],
                            card_name=pending.get("card_name", ""),
                            source_card_id=pending.get("source_card_id"),
                        )
                    else:
                        board["log"].remove(top_id)
                        board["hand"].append(top_id)
                    handled = True
            if not handled and effect.get("else_effects"):
                enqueue_effects(
                    room_id, sid, effect["else_effects"],
                    card_name=pending.get("card_name", ""),
                    source_liver_idx=pending.get("source_liver_idx"),
                    source_card_id=pending.get("source_card_id"),
                    context=dict(ctx),
                )
    elif eff_type == "reveal_top_check":
        # デッキ上N枚を公開して下へ。Lv条件で then/else を分岐 (イブラヒム系)
        amount = effect.get("amount", 3)
        top = _reveal_top_to_bottom(board, amount)
        levels = [card_level(cid, in_deck=True) for cid in top]
        check = effect.get("check")
        if check == "all_same_level":
            ok = len(top) == amount and len(set(levels)) == 1
        elif check == "all_level_3":
            ok = len(top) == amount and all(lv == 3 for lv in levels)
        elif check == "any_not_level_3":
            ok = any(lv != 3 for lv in levels)
        else:
            ok = False
        branch = effect.get("then_effects") if ok else effect.get("else_effects")
        if branch:
            enqueue_effects(
                room_id, sid, branch,
                card_name=pending.get("card_name", ""),
                source_liver_idx=pending.get("source_liver_idx"),
                source_card_id=pending.get("source_card_id"),
                context=dict(ctx),
            )
    elif eff_type == "reveal_top_buff_by_power_sum":
        # NJ-SD02-005: 公開したライバーのパワー合計分アップ
        top = _reveal_top_to_bottom(board, effect.get("amount", 3))
        total = sum(
            (card_info(cid).get("power") or 0)
            for cid in top
            if card_info(cid).get("type") == "LIVER"
        )
        _, idx, liver = _source_liver(game, pending)
        if liver is not None:
            liver["temp_power"] = liver.get("temp_power", 0) + total
    elif eff_type == "log_self":
        _, idx, liver = _source_liver(game, pending)
        if idx is not None:
            log_own_liver_by_effect(room_id, sid, idx)
    elif eff_type == "absorb_deck_top":
        # ステージ/チャンネルの下にデッキ上1枚を置く
        if board["deck"]:
            cid = board["deck"].pop(0)
            _put_under(board, pending.get("source_card_id"), cid)
            _check_under_threshold(room_id, pending, effect)
    elif eff_type == "send_self_and_under_to_deck_bottom_and_spawn":
        # SD02-016 の2段目など（候補選択は別途キュー済み前提の簡易版）
        pass
    elif eff_type == "under_threshold_check":
        _check_under_threshold(room_id, pending, effect)
    elif eff_type == "send_stage_and_under_to_deck_bottom":
        src_id = pending.get("source_card_id")
        if src_id in board.get("stages", []):
            board["stages"].remove(src_id)
            under = board.get("stage_under", {}).pop(src_id, [])
            board["deck"].extend(under + [src_id])
    elif eff_type == "log_stage_self":
        src_id = pending.get("source_card_id")
        if src_id in board.get("stages", []):
            board["stages"].remove(src_id)
            board["log"].append(src_id)
            for under_id in board.get("stage_under", {}).pop(src_id, []):
                board["log"].append(under_id)
    elif eff_type == "return_set_then_set":
        # NJ-BP01-062 チャンネル起動: セットを手札に戻し、手札1枚をセット
        if board["set_zone"]:
            board["hand"].append(board["set_zone"].pop(0))
            enqueue_effects(
                room_id, sid,
                [{
                    "type": "set_from_hand",
                    "target": "my_hand_select",
                    "message": "セットエリアに置く手札を選んでください",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=pending.get("source_card_id"),
            )
    elif eff_type == "opp_flip_controller_color":
        # NJ-BP01-088: 相手に自分のカラーカード1枚を表にさせる
        enqueue_effects(
            room_id, opp_sid,
            [{
                "target": "candidate_select",
                "type": "flip_controller_color",
                "candidate_source": {"source": "confirm", "options": []},
                "message": "表にする相手（効果使用者）のカラーカードを選んでください",
                "context": {"controller_sid": sid},
                "build_options_for": "controller_hidden_colors",
            }],
            card_name=pending.get("card_name", ""),
            source_card_id=pending.get("source_card_id"),
        )
    elif eff_type == "respawn_destroyed_liver":
        # NJ-BP01-089: バトルでログに置かれたライバーをヨコで登場
        cid = ctx.get("destroyed_card_id")
        if cid and cid in board["log"] and len(board["livers"]) < 5:
            board["log"].remove(cid)
            spawn_liver(room_id, sid, cid, state="rest")
    elif eff_type == "return_winner_to_hand":
        # NJ-BP01-095: バトル勝利した相手ライバーを手札に戻す
        winner_sid = ctx.get("winner_sid")
        winner_idx = ctx.get("winner_idx")
        winner_card_id = ctx.get("winner_card_id")
        if winner_sid in game["board"]:
            w_board = game["board"][winner_sid]
            idx = None
            if (
                isinstance(winner_idx, int)
                and 0 <= winner_idx < len(w_board["livers"])
                and (not winner_card_id or w_board["livers"][winner_idx]["id"] == winner_card_id)
            ):
                idx = winner_idx
            elif winner_card_id:
                idx = next(
                    (i for i, l in enumerate(w_board["livers"]) if l["id"] == winner_card_id),
                    None,
                )
            if idx is not None:
                w_board["hand"].append(w_board["livers"].pop(idx)["id"])
    elif eff_type == "return_all_opp_same_level_as_discarded":
        # NJ-BP01-118 大敗
        discarded_id = ctx.get("discarded_card_id")
        if discarded_id:
            lv = card_level(discarded_id)
            survivors = []
            for liver in opp_board["livers"]:
                if card_level(liver["id"]) == lv:
                    opp_board["hand"].append(liver["id"])
                else:
                    survivors.append(liver)
            opp_board["livers"] = survivors
    elif eff_type == "send_under_to_deck_bottom_and_draw_to_5":
        under = _under_cards(board, pending.get("source_card_id"))
        board["deck"].extend(under)
        under.clear()
        while len(board["hand"]) < 5 and board["deck"]:
            board["hand"].append(board["deck"].pop(0))


def _put_under(board, source_card_id, card_id):
    """ステージ/チャンネルの下にカードを置く。"""
    if source_card_id and source_card_id in board.get("stages", []):
        board.setdefault("stage_under", {}).setdefault(source_card_id, []).append(card_id)
    else:
        board.setdefault("channel_under", []).append(card_id)


def _under_cards(board, source_card_id):
    if source_card_id and source_card_id in board.get("stages", []):
        return board.setdefault("stage_under", {}).setdefault(source_card_id, [])
    return board.setdefault("channel_under", [])


def _check_under_threshold(room_id, pending, effect):
    """下のカードが閾値以上なら、後続効果をキューする（各カード定義側で指定）。"""
    game = rooms_data[room_id]["game"]
    sid = pending["player_sid"]
    board = game["board"][sid]
    under = _under_cards(board, pending.get("source_card_id"))
    threshold = effect.get("under_threshold", 3)
    if len(under) >= threshold and effect.get("threshold_effects"):
        enqueue_effects(
            room_id, sid, effect["threshold_effects"],
            card_name=pending.get("card_name", ""),
            source_card_id=pending.get("source_card_id"),
            context=dict(pending.get("context", {})),
        )


def do_sp_call(game, attacker_sid, opp_sid, attacker_card, attacker_idx=None):
    """SPコールの簡易自動処理。

    攻撃ライバーの色で相手の裏向きカラーカード1枚にコールする。
    色が一致する裏向きカードを優先して表にし、一致すれば虹エリア扱い
    (is_rainbow=True)にする。一致する裏向きが無ければ裏向きを1枚表にする
    (失敗扱い)。SPコールはブロッカー等で中止されない前提。
    """
    opp_board = game["board"][opp_sid]
    if attacker_idx is not None:
        attacker_colors = liver_colors(game, attacker_sid, attacker_idx)
    else:
        attacker_colors = parse_card_colors(attacker_card)
    hidden = [
        c
        for c in opp_board["color_zone"]
        if not c["is_open"] and not c["is_rainbow"]
    ]
    if not hidden:
        return False
    match = next((c for c in hidden if c["color"] in attacker_colors), None)
    if match is not None:
        match["is_open"] = True
        match["is_rainbow"] = True
        return True
    hidden[0]["is_open"] = True
    return False


def _once_per_turn_ok(game, sid, card_id, trigger):
    key = f"{sid}:{card_id}:{trigger}"
    used = game.setdefault("used_this_turn", [])
    if key in used:
        return False
    used.append(key)
    return True


def trigger_battle_win_effects(room_id, winner_sid, winner_card, winner_idx):
    """バトル勝利時の効果を処理する。

    - 勝利ライバー自身の on_battle_win（sp_call は即時自動処理）
    - 自分の他のライバー/ステージ/チャンネルの on_my_liver_battle_win
      （NJ-BP01-021/023/030、SD01-001 等）
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    loser_sid = opp_sid_of(room_id, winner_sid)
    winner_board = game["board"][winner_sid]
    winner_id = winner_card.id if winner_card else None
    winner_name = winner_card.name if winner_card else ""
    winner_tags = get_card_tags(winner_id) if winner_id else []

    if winner_id:
        queued = []
        for eff in CARD_EFFECTS_DEF.get(winner_id, []):
            if eff.get("trigger") != "on_battle_win":
                continue
            if eff.get("condition_played_this_turn"):
                liver = winner_board["livers"][winner_idx] if winner_idx is not None and winner_idx < len(winner_board["livers"]) else None
                if not liver or not liver.get("played_this_turn"):
                    continue
            if eff.get("condition_per_turn") and not _once_per_turn_ok(
                game, winner_sid, winner_id, "on_battle_win"
            ):
                continue
            if eff.get("type") == "sp_call":
                do_sp_call(game, winner_sid, loser_sid, winner_card, winner_idx)
            else:
                queued.append(eff)
        if queued:
            enqueue_effects(
                room_id, winner_sid, queued, card_name=winner_name,
                source_liver_idx=winner_idx, source_card_id=winner_id,
            )

    # 自分の他のカードの「自分のライバーがバトル勝利時」
    sources = []
    for i, liver in enumerate(winner_board["livers"]):
        if i != winner_idx:
            sources.append((liver["id"], i))
    for stage_id in winner_board.get("stages", []):
        sources.append((stage_id, None))
    if winner_board.get("channel"):
        sources.append((winner_board["channel"], None))

    for src_id, src_idx in sources:
        for eff in CARD_EFFECTS_DEF.get(src_id, []):
            if eff.get("trigger") != "on_my_liver_battle_win":
                continue
            if eff.get("exclude_win_name") == winner_name:
                continue
            if eff.get("condition_win_tag") and eff["condition_win_tag"] not in winner_tags:
                continue
            if eff.get("condition_per_turn") and not _once_per_turn_ok(
                game, winner_sid, src_id, "on_my_liver_battle_win"
            ):
                continue
            if eff.get("type") == "sp_call_to_hidden_color":
                do_sp_call(game, winner_sid, loser_sid, winner_card, winner_idx)
            else:
                enqueue_effects(
                    room_id, winner_sid, [eff],
                    card_name=card_info(src_id).get("name", src_id),
                    source_liver_idx=src_idx, source_card_id=src_id,
                )


def trigger_destroyed_in_battle_effects(
    room_id, destroyed_sid, destroyed_card_id, winner_sid=None, winner_idx=None
):
    """バトルでログに置かれた時の効果を発火させる。

    - 破壊されたカード自身の on_destroyed_in_battle（ターン不問、NJ-BP01-035）
    - on_destroyed_in_battle_in_opp_turn（相手ターン中のみ、SD02-011/067/095）
    - 自分のステージ/チャンネルの on_my_liver_destroyed_in_opp_turn
      （SD03-001、NJ-BP01-089）。吸収系はログから下へ移す。
    戻り値: 破壊されたカードがログ以外（下）へ移った場合 True。
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return False
    game = rooms_data[room_id]["game"]
    board = game["board"][destroyed_sid]
    is_opp_turn = game.get("turn_player_sid") != destroyed_sid
    moved_under = False

    # ステージ/チャンネルの吸収系を先に処理（ログ→下）
    if is_opp_turn:
        sources = list(board.get("stages", []))
        if board.get("channel"):
            sources.append(board["channel"])
        for src_id in sources:
            for eff in CARD_EFFECTS_DEF.get(src_id, []):
                if eff.get("trigger") != "on_my_liver_destroyed_in_opp_turn":
                    continue
                if eff.get("condition_destroyed_name") and card_info(destroyed_card_id).get("name") != eff["condition_destroyed_name"]:
                    continue
                if eff.get("condition_destroyed_tag") and eff["condition_destroyed_tag"] not in get_card_tags(destroyed_card_id):
                    continue
                if eff.get("condition_per_turn") and not _once_per_turn_ok(
                    game, destroyed_sid, src_id, "on_my_liver_destroyed_in_opp_turn"
                ):
                    continue
                if eff.get("type") == "absorb_destroyed_liver":
                    if destroyed_card_id in board["log"]:
                        board["log"].remove(destroyed_card_id)
                        _put_under(board, src_id, destroyed_card_id)
                        moved_under = True
                    if eff.get("threshold_effects"):
                        _check_under_threshold(
                            room_id,
                            {"player_sid": destroyed_sid, "source_card_id": src_id,
                             "card_name": card_info(src_id).get("name", src_id),
                             "context": {}},
                            eff,
                        )
                else:
                    enqueue_effects(
                        room_id, destroyed_sid, [eff],
                        card_name=card_info(src_id).get("name", src_id),
                        source_card_id=src_id,
                        context={"destroyed_card_id": destroyed_card_id},
                    )

    effects = []
    for eff in CARD_EFFECTS_DEF.get(destroyed_card_id, []):
        trig = eff.get("trigger")
        if trig == "on_destroyed_in_battle":
            effects.append(eff)
        elif trig == "on_destroyed_in_battle_in_opp_turn" and is_opp_turn:
            if eff.get("condition_my_log_tag_count"):
                cond = eff["condition_my_log_tag_count"]
                count = sum(
                    1 for cid in board["log"]
                    if cond["tag"] in get_card_tags(cid)
                    and card_info(cid).get("type") == "LIVER"
                )
                if count < cond["count"]:
                    continue
            effects.append(eff)
    if effects:
        enqueue_effects(
            room_id, destroyed_sid, effects,
            card_name=card_info(destroyed_card_id).get("name", destroyed_card_id),
            source_card_id=destroyed_card_id,
            context={
                "destroyed_card_id": destroyed_card_id,
                "winner_sid": winner_sid,
                "winner_idx": winner_idx,
                "winner_card_id": (
                    game["board"][winner_sid]["livers"][winner_idx]["id"]
                    if winner_sid in game["board"]
                    and isinstance(winner_idx, int)
                    and 0 <= winner_idx < len(game["board"][winner_sid]["livers"])
                    else None
                ),
            },
        )
    return moved_under


def check_channel_triggers(room_id):
    """カラーカードが表になったことによるチャンネルトリガーを検出して発火する。

    相手ターン中に自分のカラーが表になり、色がチャンネルのトリガー色に
    一致した場合に発動する。盤面のスナップショット差分で検出する。
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    snapshot = game.setdefault("_open_color_snapshot", {})
    for sid, board in game["board"].items():
        prev = snapshot.get(sid)
        current = [c["is_open"] or c["is_rainbow"] for c in board["color_zone"]]
        if prev is not None and game.get("turn_player_sid") != sid:
            channel_id = board.get("channel")
            if channel_id:
                for i, (was, now) in enumerate(zip(prev, current)):
                    if now and not was:
                        color = board["color_zone"][i]["color"]
                        for eff in CARD_EFFECTS_DEF.get(channel_id, []):
                            if eff.get("trigger") != "channel_trigger":
                                continue
                            if color in eff.get("trigger_colors", []):
                                enqueue_effects(
                                    room_id, sid, [eff],
                                    card_name=card_info(channel_id).get("name", channel_id),
                                    source_card_id=channel_id,
                                )
        snapshot[sid] = current


# ==========================================
# 防御応答（ブロッカー / 身代わり）ヘルパー
# ==========================================
def find_effect(card_id, trigger, eff_type):
    """CARD_EFFECTS_DEF から (trigger, type) が一致する効果定義を1つ返す。"""
    for eff in CARD_EFFECTS_DEF.get(card_id, []):
        if eff.get("trigger") == trigger and eff.get("type") == eff_type:
            return eff
    return None


def is_blocker_card(card_id):
    """ブロッカー持ちカードか（trigger on_attacked / type blocker）。"""
    return find_effect(card_id, "on_attacked", "blocker") is not None


def compute_defense_options(game, def_sid, action_type, target_idx):
    """攻撃/カラーコールを受けた側が選べる防御応答の候補を計算する。

    - block: stand 状態のブロッカー持ちライバー（cannot_action /
      cannot_block が付いたライバーは発動できない）。
    - sacrifice: 攻撃時のみ。ヨコの身代わり中止カード（SD02-006/BP01-006/076）。
    - sacrifice_other: NJ-BP01-015 が初めて攻撃された時、他の味方を
      ログに置いて攻撃を中止する。
    - channel_sacrifice_cancel_color: NJ-BP01-002 チャンネル。相手の
      そのターン最初のカラーコール時、ヨコの「でびでび・でびる」を
      ログに置いて中止する。
    - flip_own_color_cancel: NJ-BP01-085。ヨコのこのカードで、自分の
      裏カラーを表にしてカラーコールを中止する（各ターン1度）。
    """
    def_board = game["board"][def_sid]
    target_name = None
    target_liver = None
    if (
        action_type == "attack"
        and target_idx is not None
        and 0 <= target_idx < len(def_board["livers"])
    ):
        target_liver = def_board["livers"][target_idx]
        target_name = card_info(target_liver["id"]).get("name")

    options = []
    for idx, liver in enumerate(def_board["livers"]):
        card_name = card_info(liver["id"]).get("name", liver["id"])
        if (
            liver.get("state") == "stand"
            and not liver.get("cannot_action")
            and not liver.get("cannot_block")
            and is_blocker_card(liver["id"])
        ):
            options.append(
                {
                    "kind": "block",
                    "liver_idx": idx,
                    "card_id": liver["id"],
                    "card_name": card_name,
                    "label": f"ブロッカー: {card_name}",
                }
            )
        if action_type == "attack":
            sac = find_effect(
                liver["id"],
                "on_other_attacked",
                "sacrifice_self_to_cancel_attack",
            )
            if (
                sac is not None
                and liver.get("state") == sac.get("condition_state", "rest")
                and idx != target_idx
                and sac.get("exclude_attacked_name") != target_name
            ):
                options.append(
                    {
                        "kind": "sacrifice",
                        "liver_idx": idx,
                        "card_id": liver["id"],
                        "card_name": card_name,
                        "label": f"身代わり: {card_name}",
                    }
                )

    # NJ-BP01-015: 初めて攻撃されたとき、他の味方をログに置いて中止
    if (
        action_type == "attack"
        and target_liver is not None
        and target_liver["id"] == "NJ-BP01-015"
        and not target_liver.get("attacked_this_turn")
    ):
        for idx, liver in enumerate(def_board["livers"]):
            if idx == target_idx:
                continue
            card_name = card_info(liver["id"]).get("name", liver["id"])
            options.append(
                {
                    "kind": "sacrifice_other",
                    "liver_idx": idx,
                    "card_id": liver["id"],
                    "card_name": card_name,
                    "label": f"鷹宮リオンの効果: {card_name}をログに置いて攻撃を中止",
                }
            )

    if action_type == "color_call":
        # NJ-BP01-002 チャンネル
        if (
            def_board.get("channel") == "NJ-BP01-002"
            and game.get("color_calls_this_turn", 0) == 0
        ):
            for idx, liver in enumerate(def_board["livers"]):
                if (
                    liver.get("state") == "rest"
                    and card_info(liver["id"]).get("name") == "でびでび・でびる"
                ):
                    options.append(
                        {
                            "kind": "channel_sacrifice_cancel_color",
                            "liver_idx": idx,
                            "card_id": liver["id"],
                            "card_name": "でびでび・でびる",
                            "label": "チャンネル効果: でびでび・でびるをログに置いてカラーコールを中止",
                        }
                    )
        # NJ-BP01-085
        key = f"{def_sid}:NJ-BP01-085:flip_cancel"
        if key not in game.get("used_this_turn", []) and any(
            not c["is_open"] and not c["is_rainbow"] for c in def_board["color_zone"]
        ):
            for idx, liver in enumerate(def_board["livers"]):
                if liver["id"] == "NJ-BP01-085" and liver.get("state") == "rest":
                    options.append(
                        {
                            "kind": "flip_own_color_cancel",
                            "liver_idx": idx,
                            "card_id": liver["id"],
                            "card_name": "リゼ・ヘルエスタ",
                            "label": "リゼ・ヘルエスタの効果: 自分の裏カラーを表にしてカラーコールを中止",
                        }
                    )
    return options


def resolve_battle(room_id, atk_sid, atk_idx, def_sid, def_idx):
    """ライバー同士のバトルを解決する（攻撃者は rest 化済みの前提）。

    パワーを比べ、低い方をログへ。同値は両方をログへ。
    NJ-BP01-108 の置換効果（手札の#特異性 を捨ててログ行きを回避）が
    使える場合は、防御側の選択待ちにして解決を保留する。
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    atk_board = game["board"][atk_sid]
    def_board = game["board"][def_sid]
    if not (0 <= atk_idx < len(atk_board["livers"])):
        return
    if not (0 <= def_idx < len(def_board["livers"])):
        return
    atk_power = effective_power(game, atk_sid, atk_idx)
    def_power = effective_power(game, def_sid, def_idx)
    attacker_card = Card.query.get(atk_board["livers"][atk_idx]["id"])
    target_card = Card.query.get(def_board["livers"][def_idx]["id"])

    # NJ-BP01-108: 相手の攻撃で初めてログに置かれる際、手札の#特異性 で置換可能
    def_liver = def_board["livers"][def_idx]
    if (
        atk_power >= def_power
        and def_liver["id"] == "NJ-BP01-108"
        and not def_liver.get("replacement_used_this_turn")
        and any("#特異性" in get_card_tags(cid) for cid in def_board["hand"])
        and game.get("turn_player_sid") == atk_sid
    ):
        def_liver["replacement_used_this_turn"] = True
        enqueue_effects(
            room_id, def_sid,
            [{
                "target": "candidate_select",
                "type": "replacement_discard_or_destroy",
                "candidate_source": {
                    "source": "confirm",
                    "options": [
                        {"label": "手札の#特異性 をログに置いて回避する", "value": "replace"},
                        {"label": "回避しない（ログに置かれる）", "value": "destroy"},
                    ],
                },
                "message": "獅子堂あかりがログに置かれる代わりに、手札の#特異性 をログに置きますか？",
                "context": {
                    "battle_atk_sid": atk_sid, "battle_atk_idx": atk_idx,
                    "battle_def_sid": def_sid, "battle_def_idx": def_idx,
                    "battle_atk_power": atk_power, "battle_def_power": def_power,
                },
            }],
            card_name="獅子堂あかり", source_liver_idx=def_idx,
            source_card_id="NJ-BP01-108",
        )
        return

    _finish_battle(room_id, atk_sid, atk_idx, def_sid, def_idx, atk_power, def_power)


def _finish_battle(room_id, atk_sid, atk_idx, def_sid, def_idx, atk_power, def_power):
    game = rooms_data[room_id]["game"]
    atk_board = game["board"][atk_sid]
    def_board = game["board"][def_sid]
    attacker_card = Card.query.get(atk_board["livers"][atk_idx]["id"])
    target_card = Card.query.get(def_board["livers"][def_idx]["id"])

    if atk_power > def_power:
        removed = def_board["livers"].pop(def_idx)
        def_board["log"].append(removed["id"])
        trigger_battle_win_effects(room_id, atk_sid, attacker_card, atk_idx)
        trigger_destroyed_in_battle_effects(
            room_id, def_sid, removed["id"], winner_sid=atk_sid, winner_idx=atk_idx
        )
    elif atk_power < def_power:
        removed = atk_board["livers"].pop(atk_idx)
        atk_board["log"].append(removed["id"])
        trigger_battle_win_effects(room_id, def_sid, target_card, def_idx)
        trigger_destroyed_in_battle_effects(
            room_id, atk_sid, removed["id"], winner_sid=def_sid, winner_idx=def_idx
        )
    else:
        removed_def = def_board["livers"].pop(def_idx)
        def_board["log"].append(removed_def["id"])
        removed_atk = atk_board["livers"].pop(atk_idx)
        atk_board["log"].append(removed_atk["id"])
        trigger_destroyed_in_battle_effects(room_id, def_sid, removed_def["id"])
        trigger_destroyed_in_battle_effects(room_id, atk_sid, removed_atk["id"])


def resolve_color_call(room_id, atk_sid, atk_idx, def_sid, target_idx):
    """カラーコールを解決する（攻撃者は rest 化済みの前提）。"""
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    atk_board = game["board"][atk_sid]
    def_board = game["board"][def_sid]
    if not (0 <= atk_idx < len(atk_board["livers"])):
        return
    if not (0 <= target_idx < len(def_board["color_zone"])):
        return
    attacker = atk_board["livers"][atk_idx]
    attacker_card = Card.query.get(attacker["id"])
    if attacker_card is None:
        return
    target_color = def_board["color_zone"][target_idx]
    target_color["is_open"] = True
    attacker_colors = liver_colors(game, atk_sid, atk_idx)
    if target_color["color"] in attacker_colors:
        target_color["is_rainbow"] = True
        # 攻撃ライバー自身のカラーコール成功時
        effects = []
        for e in CARD_EFFECTS_DEF.get(attacker_card.id, []):
            if e.get("trigger") != "on_color_call_success":
                continue
            if e.get("condition_opp_all_color_open") and not all(
                c["is_open"] or c["is_rainbow"] for c in def_board["color_zone"]
            ):
                continue
            if e.get("condition_per_turn") and not _once_per_turn_ok(
                game, atk_sid, attacker_card.id, "on_color_call_success"
            ):
                continue
            effects.append(e)
        if effects:
            enqueue_effects(
                room_id, atk_sid, effects, card_name=attacker_card.name,
                source_liver_idx=atk_idx, source_card_id=attacker_card.id,
            )
        # 自分のライバー/ステージ/チャンネルの「自分のライバーが
        # カラーコール成功時」(SD04-016、NJ-BP01-068/072/075/078)
        sources = [(l["id"], i) for i, l in enumerate(atk_board["livers"])]
        sources += [(s, None) for s in atk_board.get("stages", [])]
        if atk_board.get("channel"):
            sources.append((atk_board["channel"], None))
        for src_id, src_idx in sources:
            for eff in CARD_EFFECTS_DEF.get(src_id, []):
                if eff.get("trigger") != "on_my_liver_color_call_success":
                    continue
                if eff.get("condition_field_tag") and eff["condition_field_tag"] not in get_card_tags(attacker_card.id):
                    continue
                if eff.get("condition_opp_all_color_open") and not all(
                    c["is_open"] or c["is_rainbow"] for c in def_board["color_zone"]
                ):
                    continue
                if eff.get("condition_per_turn") and not _once_per_turn_ok(
                    game, atk_sid, src_id, "on_my_liver_color_call_success"
                ):
                    continue
                enqueue_effects(
                    room_id, atk_sid, [eff],
                    card_name=card_info(src_id).get("name", src_id),
                    source_liver_idx=src_idx,
                    source_card_id=src_id,
                )


def check_game_end(room_id):
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return False
    game = rooms_data[room_id]["game"]
    players_sids = list(rooms_data[room_id]["players"].keys())
    if len(players_sids) != 2:
        return False

    p1_sid, p2_sid = players_sids[0], players_sids[1]
    p1_board, p2_board = game["board"][p1_sid], game["board"][p2_sid]

    p1_rainbow = sum(1 for c in p1_board["color_zone"] if c["is_rainbow"])
    p2_rainbow = sum(1 for c in p2_board["color_zone"] if c["is_rainbow"])

    winner_sid = None
    end_message = ""

    if p1_rainbow >= 7:
        winner_sid = p2_sid
        end_message = "勝負あり！(虹エリアが7色揃いました)"
    elif p2_rainbow >= 7:
        winner_sid = p1_sid
        end_message = "勝負あり！(虹エリアが7色揃いました)"
    elif len(p1_board["deck"]) == 0 or len(p2_board["deck"]) == 0:
        if len(p1_board["deck"]) == 0 and len(p2_board["deck"]) > 0:
            if p1_rainbow < p2_rainbow:
                winner_sid = p1_sid
            elif p2_rainbow < p1_rainbow:
                winner_sid = p2_sid
            else:
                winner_sid = p2_sid
        elif len(p2_board["deck"]) == 0 and len(p1_board["deck"]) > 0:
            if p2_rainbow < p1_rainbow:
                winner_sid = p2_sid
            elif p1_rainbow < p2_rainbow:
                winner_sid = p1_sid
            else:
                winner_sid = p1_sid
        if winner_sid:
            end_message = "デッキが0枚になりました！判定に入ります..."

    if winner_sid:
        emit("game_state_updated", game, to=room_id)
        for p in rooms_data[room_id]["players"].values():
            p["ready"] = False
        del rooms_data[room_id]["game"]
        emit(
            "match_ended",
            {"message": end_message, "winner_sid": winner_sid},
            to=room_id,
        )
        emit("room_updated", rooms_data[room_id]["players"], to=room_id)
        return True
    return False


# ==========================================
# Socket.IO イベント
# ==========================================
@socketio.on("connect")
def handle_connect():
    if current_user.is_authenticated:
        print(f"ユーザー接続: {current_user.username} (SID: {request.sid})")


@socketio.on("disconnect")
def handle_disconnect():
    for room_id, data in list(rooms_data.items()):
        if request.sid in data["players"]:
            del data["players"][request.sid]
            if len(data["players"]) == 0:
                del rooms_data[room_id]
            else:
                emit("room_updated", data["players"], to=room_id)
            break


@socketio.on("join_match_room")
def on_join_match_room(data):
    room_id = data.get("room_id")
    deck_id = data.get("deck_id")
    username = current_user.username
    if not room_id or not deck_id:
        emit("join_error", {"message": "ルームIDまたはデッキが選択されていません"})
        return
    if room_id not in rooms_data:
        rooms_data[room_id] = {"players": {}}
    if (
        len(rooms_data[room_id]["players"]) >= 2
        and request.sid not in rooms_data[room_id]["players"]
    ):
        emit("join_error", {"message": "ルームが満員です"})
        return

    join_room(room_id)
    rooms_data[room_id]["players"][request.sid] = {
        "username": username,
        "deck_id": deck_id,
        "ready": False,
    }
    emit("join_success", {"room_id": room_id})
    emit("room_updated", rooms_data[room_id]["players"], to=room_id)


@socketio.on("update_deck")
def on_update_deck(data):
    room_id = data.get("room_id")
    deck_id = data.get("deck_id")
    if room_id in rooms_data and request.sid in rooms_data[room_id]["players"]:
        rooms_data[room_id]["players"][request.sid]["deck_id"] = deck_id
        emit("room_updated", rooms_data[room_id]["players"], to=room_id)


@socketio.on("toggle_ready")
def on_toggle_ready(data):
    room_id = data.get("room_id")
    if room_id in rooms_data and request.sid in rooms_data[room_id]["players"]:
        rooms_data[room_id]["players"][request.sid]["ready"] = not rooms_data[room_id][
            "players"
        ][request.sid]["ready"]
        emit("room_updated", rooms_data[room_id]["players"], to=room_id)

        players_sids = list(rooms_data[room_id]["players"].keys())
        if len(players_sids) == 2 and all(
            p["ready"] for p in rooms_data[room_id]["players"].values()
        ):
            board = {}
            for sid in players_sids:
                deck_id = rooms_data[room_id]["players"][sid]["deck_id"]
                deck_data = Deck.query.get(deck_id)
                cards_json = json.loads(deck_data.cards)
                main_deck = cards_json.get("main", [])
                random.shuffle(main_deck)

                colors = [
                    "RED",
                    "ORANGE",
                    "YELLOW",
                    "GREEN",
                    "LIGHTBLUE",
                    "BLUE",
                    "PURPLE",
                ]
                random.shuffle(colors)
                color_zone = [
                    {"color": c, "is_open": False, "is_rainbow": False} for c in colors
                ]

                board[sid] = {
                    "channel": cards_json.get("channel"),
                    "deck": main_deck,
                    "hand": [],
                    "livers": [],
                    "stages": [],
                    "stage_under": {},
                    "channel_under": [],
                    "log": [],
                    "set_zone": [],
                    "color_zone": color_zone,
                    "mulligan_done": False,
                    "has_set_this_turn": False,
                }

            p1_sid, p2_sid = players_sids[0], players_sids[1]
            board[p1_sid]["hand"], board[p1_sid]["deck"] = (
                board[p1_sid]["deck"][:5],
                board[p1_sid]["deck"][5:],
            )
            board[p2_sid]["hand"], board[p2_sid]["deck"] = (
                board[p2_sid]["deck"][:7],
                board[p2_sid]["deck"][7:],
            )

            rooms_data[room_id]["game"] = {
                "turn_player_sid": p1_sid,
                "phase": "main",
                "turn_count": 1,
                "board": board,
                "pending_defense": None,
                "pending_action": None,
                "effect_queue": [],
                "used_this_turn": [],
                "color_calls_this_turn": 0,
                "_open_color_snapshot": {
                    s: [False] * 7 for s in players_sids
                },
            }
            emit(
                "match_start",
                {"message": "対戦開始！", "game": rooms_data[room_id]["game"]},
                to=room_id,
            )


@socketio.on("declare_action")
def on_declare_action(data):
    room_id = data.get("room_id")
    action_type = data.get("action_type")
    attacker_idx = data.get("attacker_idx")
    target_idx = data.get("target_idx")
    sid = request.sid

    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        if game.get("pending_defense"):
            emit("play_error", {"message": "相手の応答待ちです。"}, to=sid)
            return
        if game.get("pending_action"):
            emit("play_error", {"message": "効果の解決中です。"}, to=sid)
            return
        if game["turn_player_sid"] == sid and game["phase"] == "action":
            my_board = game["board"][sid]
            opp_sid = opp_sid_of(room_id, sid)
            opp_board = game["board"][opp_sid]

            if attacker_idx is None or not (
                0 <= attacker_idx < len(my_board["livers"])
            ):
                emit("play_error", {"message": "攻撃するライバーが正しくありません。"}, to=sid)
                return
            attacker = my_board["livers"][attacker_idx]
            if attacker.get("state") != "stand":
                emit("play_error", {"message": "ヨコのライバーは行動できません。"}, to=sid)
                return
            if attacker.get("cannot_action"):
                emit(
                    "play_error",
                    {"message": "このライバーは効果により攻撃とカラーコールができません。"},
                    to=sid,
                )
                return
            if attacker.get("cannot_attack_or_color_call"):
                emit(
                    "play_error",
                    {"message": "このライバーは効果により攻撃とカラーコールができません。"},
                    to=sid,
                )
                return
            if action_type == "color_call" and attacker.get("cannot_color_call"):
                emit(
                    "play_error",
                    {"message": "このライバーは効果によりカラーコールができません。"},
                    to=sid,
                )
                return

            if action_type == "attack":
                if target_idx is None or not (
                    0 <= target_idx < len(opp_board["livers"])
                ):
                    emit("play_error", {"message": "攻撃対象が正しくありません。"}, to=sid)
                    return
                target = opp_board["livers"][target_idx]
                if target.get("state") != "rest":
                    emit(
                        "play_error",
                        {"message": "攻撃できるのは相手のヨコのライバーだけです。"},
                        to=sid,
                    )
                    return
            if action_type == "color_call":
                if target_idx is None or not (
                    0 <= target_idx < len(opp_board["color_zone"])
                ):
                    emit("play_error", {"message": "カラーコールの対象が正しくありません。"}, to=sid)
                    return

            if action_type in ("attack", "color_call"):
                options = compute_defense_options(
                    game, opp_sid, action_type, target_idx
                )
                attacker["state"] = "rest"

                if action_type == "attack":
                    target = opp_board["livers"][target_idx]
                    # NJ-BP01-013: 「鷹宮リオン」以外の味方が攻撃された時
                    # ターン1回、攻撃されたカードのパワー+1000（自動）
                    if card_info(target["id"]).get("name") != "鷹宮リオン":
                        for liver in opp_board["livers"]:
                            if liver["id"] == "NJ-BP01-013" and _once_per_turn_ok(
                                game, opp_sid, "NJ-BP01-013", "attacked_buff"
                            ):
                                target["temp_power"] = target.get("temp_power", 0) + 1000
                                break
                    target["attacked_this_turn"] = True
                else:
                    # NJ-BP01-091 チャンネル: Lv2の#特異性 がカラーコールした時
                    if (
                        my_board.get("channel") == "NJ-BP01-091"
                        and card_level(attacker["id"]) == 2
                        and "#特異性" in get_card_tags(attacker["id"])
                        and _once_per_turn_ok(game, sid, "NJ-BP01-091", "color_call_flip")
                    ):
                        enqueue_effects(
                            room_id, sid,
                            [{
                                "target": "opp_color_zone_select",
                                "type": "open_opp_color",
                                "message": "相手のカラーカードを1枚選んで表にしてください",
                            }],
                            card_name="石神のぞみ", source_card_id="NJ-BP01-091",
                        )

                if options:
                    attacker_card = Card.query.get(attacker["id"])
                    game["pending_defense"] = {
                        "defender_sid": opp_sid,
                        "attacker_sid": sid,
                        "action_type": action_type,
                        "attacker_idx": attacker_idx,
                        "target_idx": target_idx,
                        "attacker_card_id": attacker["id"],
                        "attacker_card_name": attacker_card.name
                        if attacker_card
                        else attacker["id"],
                        "options": options,
                        "message": "攻撃を受けています。ブロッカーなどを発動しますか？",
                    }
                    if action_type == "color_call":
                        game["color_calls_this_turn"] = (
                            game.get("color_calls_this_turn", 0) + 1
                        )
                    emit("game_state_updated", game, to=room_id)
                    return
                if action_type == "attack":
                    resolve_battle(room_id, sid, attacker_idx, opp_sid, target_idx)
                else:
                    game["color_calls_this_turn"] = (
                        game.get("color_calls_this_turn", 0) + 1
                    )
                    resolve_color_call(
                        room_id, sid, attacker_idx, opp_sid, target_idx
                    )
                process_pending_effects(room_id)
                check_channel_triggers(room_id)

        if check_game_end(room_id):
            return
        emit("game_state_updated", game, to=room_id)


@socketio.on("resolve_defense")
def on_resolve_defense(data):
    room_id = data.get("room_id")
    choice = data.get("choice")
    liver_idx = data.get("liver_idx")
    sid = request.sid

    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    pending = game.get("pending_defense")
    if not pending:
        return
    if pending.get("defender_sid") != sid:
        return

    def_sid = sid
    atk_sid = pending["attacker_sid"]
    def_board = game["board"][def_sid]

    def find_opt(kind):
        return next(
            (
                o
                for o in pending["options"]
                if o.get("kind") == kind and o.get("liver_idx") == liver_idx
            ),
            None,
        )

    if choice == "none":
        game["pending_defense"] = None
        if pending["action_type"] == "attack":
            resolve_battle(
                room_id, atk_sid, pending["attacker_idx"],
                def_sid, pending["target_idx"],
            )
        elif pending["action_type"] == "color_call":
            resolve_color_call(
                room_id, atk_sid, pending["attacker_idx"],
                def_sid, pending["target_idx"],
            )
    elif choice == "block":
        opt = find_opt("block")
        if (
            opt is None
            or not isinstance(liver_idx, int)
            or not (0 <= liver_idx < len(def_board["livers"]))
        ):
            emit("play_error", {"message": "ブロッカーの対象が正しくありません。"}, to=sid)
            return
        liver = def_board["livers"][liver_idx]
        if (
            liver["id"] != opt["card_id"]
            or liver.get("state") != "stand"
            or liver.get("cannot_action")
            or liver.get("cannot_block")
            or not is_blocker_card(liver["id"])
        ):
            emit("play_error", {"message": "そのライバーはブロッカーを発動できません。"}, to=sid)
            return
        liver["state"] = "rest"
        game["pending_defense"] = None
        resolve_battle(room_id, atk_sid, pending["attacker_idx"], def_sid, liver_idx)
    elif choice in ("sacrifice", "sacrifice_other", "channel_sacrifice_cancel_color"):
        opt = find_opt(choice)
        if (
            opt is None
            or not isinstance(liver_idx, int)
            or not (0 <= liver_idx < len(def_board["livers"]))
            or def_board["livers"][liver_idx]["id"] != opt["card_id"]
        ):
            emit("play_error", {"message": "対象が正しくありません。"}, to=sid)
            return
        if choice == "sacrifice":
            liver = def_board["livers"][liver_idx]
            sac = find_effect(
                liver["id"], "on_other_attacked", "sacrifice_self_to_cancel_attack"
            )
            target_name = None
            t_idx = pending["target_idx"]
            if t_idx is not None and 0 <= t_idx < len(def_board["livers"]):
                target_name = card_info(def_board["livers"][t_idx]["id"]).get("name")
            if (
                sac is None
                or liver.get("state") != sac.get("condition_state", "rest")
                or sac.get("exclude_attacked_name") == target_name
                or liver_idx == pending["target_idx"]
            ):
                emit("play_error", {"message": "そのライバーは身代わりを発動できません。"}, to=sid)
                return
        # 自分の効果でログに置く（NJ-BP01-019 等の誘発対象）
        game["pending_defense"] = None
        log_own_liver_by_effect(room_id, def_sid, liver_idx)
        # バトル/カラーコールは中止。攻撃者は rest のまま。
    elif choice == "flip_own_color_cancel":
        opt = find_opt("flip_own_color_cancel")
        if opt is None:
            emit("play_error", {"message": "対象が正しくありません。"}, to=sid)
            return
        game["used_this_turn"] = game.get("used_this_turn", []) + [
            f"{def_sid}:NJ-BP01-085:flip_cancel"
        ]
        game["pending_defense"] = None
        # 自分の裏カラー1枚を表にする（防御側が選ぶ）
        enqueue_effects(
            room_id, def_sid,
            [{
                "target": "candidate_select",
                "type": "flip_own_hidden_color",
                "candidate_source": {"source": "confirm", "options": [
                    {"label": c["color"], "value": i}
                    for i, c in enumerate(def_board["color_zone"])
                    if not c["is_open"] and not c["is_rainbow"]
                ]},
                "message": "表にする自分のカラーカードを選んでください",
            }],
            card_name="リゼ・ヘルエスタ", source_card_id="NJ-BP01-085",
        )
    else:
        emit("play_error", {"message": "選択が正しくありません。"}, to=sid)
        return

    process_pending_effects(room_id)
    check_channel_triggers(room_id)
    if check_game_end(room_id):
        return
    emit("game_state_updated", game, to=room_id)


@socketio.on("set_card")
def on_set_card(data):
    room_id = data.get("room_id")
    card_index = data.get("card_index")
    sid = request.sid

    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        # 防御側の応答待ちの間はセットできない
        if game.get("pending_defense"):
            emit(
                "play_error",
                {"message": "相手の応答待ちです。"},
                to=sid,
            )
            return
        if game["turn_player_sid"] == sid and game["phase"] == "set":
            player_board = game["board"][sid]
            if not player_board.get("has_set_this_turn"):
                if 0 <= card_index < len(player_board["hand"]):
                    card_id = player_board["hand"].pop(card_index)
                    if len(player_board["set_zone"]) > 0:
                        old_card = player_board["set_zone"].pop(0)
                        player_board["log"].append(old_card)
                    player_board["set_zone"].append(card_id)
                    player_board["has_set_this_turn"] = True
                    emit("game_state_updated", game, to=room_id)
            else:
                emit(
                    "play_error",
                    {"message": "セットフェイズに置けるカードは1ターンに1枚までです。"},
                    to=sid,
                )


@socketio.on("play_card")
def on_play_card(data):
    room_id = data.get("room_id")
    card_index = data.get("card_index")
    cost_hand = data.get("cost_hand", [])
    cost_field = data.get("cost_field", [])
    from_zone = data.get("from_zone", "hand")
    sid = request.sid

    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    if game.get("pending_defense"):
        emit("play_error", {"message": "相手の応答待ちです。"}, to=sid)
        return
    if game.get("pending_action"):
        emit("play_error", {"message": "効果の解決中です。"}, to=sid)
        return
    if game["turn_player_sid"] != sid or game["phase"] != "main":
        return
    player_board = game["board"][sid]
    target_zone = (
        player_board["hand"] if from_zone == "hand" else player_board["set_zone"]
    )
    if not (isinstance(card_index, int) and 0 <= card_index < len(target_zone)):
        return
    card_id = target_zone[card_index]
    card_data = Card.query.get(card_id)
    if card_data is None:
        emit("play_error", {"message": "カードデータが見つかりません。"}, to=sid)
        return
    cost = card_data.level if card_data.level else 0

    # コスト検証（NJ-BP01-041: 同じ#を持つイベントのコストとして2枚分）
    def cost_weight(f_idx):
        if not (0 <= f_idx < len(player_board["livers"])):
            return None
        liver_id = player_board["livers"][f_idx]["id"]
        if (
            liver_id == "NJ-BP01-041"
            and card_data.type == "EVENT"
            and set(get_card_tags(liver_id)) & set(get_card_tags(card_id))
        ):
            return 2
        return 1

    weights = [cost_weight(i) for i in cost_field]
    if any(w is None for w in weights) or any(
        not (0 <= h < len(player_board["hand"])) for h in cost_hand
    ):
        emit("play_error", {"message": "コストの指定が正しくありません。"}, to=sid)
        return
    if len(cost_hand) + sum(weights) != cost:
        emit(
            "play_error",
            {"message": f"コストが合っていません。(必要コスト: {cost}枚)"},
            to=sid,
        )
        return
    if card_data.type == "LIVER" and len(player_board["livers"]) - len(cost_field) >= 5:
        emit("play_error", {"message": "フィールドに出せるライバーは5枚までです。"}, to=sid)
        return

    for f_idx in sorted(cost_field, reverse=True):
        removed_liver = player_board["livers"].pop(f_idx)
        player_board["log"].append(removed_liver["id"])

    played_card_id = None
    if from_zone == "hand":
        indices_to_remove = sorted(set(cost_hand + [card_index]), reverse=True)
        for h_idx in indices_to_remove:
            popped_id = player_board["hand"].pop(h_idx)
            if h_idx == card_index:
                played_card_id = popped_id
            else:
                player_board["log"].append(popped_id)
    else:
        played_card_id = player_board["set_zone"].pop(card_index)
        for h_idx in sorted(cost_hand, reverse=True):
            popped_id = player_board["hand"].pop(h_idx)
            player_board["log"].append(popped_id)

    source_idx = None
    if card_data.type == "LIVER":
        player_board["livers"].append(
            {
                "id": played_card_id,
                "state": "stand",
                "temp_power": 0,
                "played_this_turn": True,
            }
        )
        source_idx = len(player_board["livers"]) - 1
    elif card_data.type == "STAGE":
        _play_stage(room_id, sid, played_card_id)
    else:
        player_board["log"].append(played_card_id)

    if card_data.type != "STAGE":
        effects = [
            e
            for e in CARD_EFFECTS_DEF.get(card_data.id, [])
            if e.get("trigger") == "on_play"
        ]
        # 条件付き登場時効果の事前判定（不発なら積まない）
        effects = [
            e for e in effects if _on_play_condition_ok(room_id, sid, e)
        ]
        if effects:
            enqueue_effects(
                room_id, sid, effects, card_name=card_data.name,
                source_liver_idx=source_idx, source_card_id=card_data.id,
            )
    if card_data.type == "LIVER":
        trigger_liver_played(room_id, sid, played_card_id)

    process_pending_effects(room_id)
    check_channel_triggers(room_id)
    if check_game_end(room_id):
        return
    emit("game_state_updated", game, to=room_id)


def _on_play_condition_ok(room_id, sid, effect):
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    opp_board = game["board"][opp_sid_of(room_id, sid)]
    if effect.get("condition_my_log_20_plus") and len(board["log"]) < 20:
        return False
    if effect.get("condition_my_color_zone_5_plus") and rainbow_count(board) < 5:
        return False
    if effect.get("condition_opp_all_color_open") and not all(
        c["is_open"] or c["is_rainbow"] for c in opp_board["color_zone"]
    ):
        return False
    if effect.get("condition_my_log_has_names"):
        log_names = {
            card_info(cid).get("name")
            for cid in board["log"]
            if card_info(cid).get("type") == "LIVER"
        }
        if not set(effect["condition_my_log_has_names"]) <= log_names:
            return False
    if effect.get("condition_field_names_any"):
        field_names = {
            card_info(l["id"]).get("name") for l in board["livers"]
        }
        if not field_names & set(effect["condition_field_names_any"]):
            return False
    return True


@socketio.on("activate_effect")
def on_activate_effect(data):
    """起動メイン効果（チャンネル/ステージ/ライバー）を発動する。"""
    room_id = data.get("room_id")
    source_kind = data.get("source_kind")  # channel / stage / liver
    index = data.get("index", 0)
    sid = request.sid
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    if game.get("pending_defense") or game.get("pending_action"):
        emit("play_error", {"message": "効果の解決中です。"}, to=sid)
        return
    if game["turn_player_sid"] != sid or game["phase"] != "main":
        emit("play_error", {"message": "起動効果は自分のメインフェイズに使えます。"}, to=sid)
        return
    board = game["board"][sid]
    source_card_id = None
    source_idx = None
    if source_kind == "channel":
        source_card_id = board.get("channel")
    elif source_kind == "stage" and board.get("stages"):
        source_card_id = board["stages"][0]
    elif source_kind == "liver" and isinstance(index, int) and 0 <= index < len(board["livers"]):
        source_card_id = board["livers"][index]["id"]
        source_idx = index
    if not source_card_id:
        emit("play_error", {"message": "起動するカードがありません。"}, to=sid)
        return
    effects = [
        e
        for e in CARD_EFFECTS_DEF.get(source_card_id, [])
        if e.get("trigger") == "on_activate_main"
    ]
    # 条件で使える効果を絞る（下のカード枚数など）
    usable = []
    for eff in effects:
        if eff.get("condition_under_cards_count") is not None:
            if len(_under_cards(board, source_card_id)) < eff["condition_under_cards_count"]:
                continue
        if eff.get("condition_requires_set_zone") and not board.get("set_zone"):
            continue
        if eff.get("condition_field_tag"):
            count = sum(
                1 for l in board["livers"]
                if eff["condition_field_tag"] in get_card_tags(l["id"])
            )
            if count < eff.get("condition_field_count", 1):
                continue
        usable.append(eff)
    if not usable:
        emit("play_error", {"message": "そのカードに使える起動効果はありません。"}, to=sid)
        return
    # ターン1回制限
    for eff in usable:
        if eff.get("condition_per_turn"):
            if not _once_per_turn_ok(game, sid, source_card_id, "on_activate_main"):
                emit("play_error", {"message": "その起動効果はこのターン使用済みです。"}, to=sid)
                return
            break
    enqueue_effects(
        room_id, sid, usable,
        card_name=card_info(source_card_id).get("name", source_card_id),
        source_liver_idx=source_idx, source_card_id=source_card_id,
    )
    process_pending_effects(room_id)
    check_channel_triggers(room_id)
    if check_game_end(room_id):
        return
    emit("game_state_updated", game, to=room_id)


@socketio.on("do_mulligan")
def on_do_mulligan(data):
    room_id = data.get("room_id")
    sid = request.sid
    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        player_board = game["board"][sid]
        if not player_board["mulligan_done"]:
            current_hand_count = len(player_board["hand"])
            player_board["deck"].extend(player_board["hand"])
            player_board["hand"] = []
            random.shuffle(player_board["deck"])
            player_board["hand"] = player_board["deck"][:current_hand_count]
            del player_board["deck"][:current_hand_count]
            player_board["mulligan_done"] = True
            emit("game_state_updated", game, to=room_id)


@socketio.on("next_phase")
def on_next_phase(data):
    room_id = data.get("room_id")
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    if game.get("pending_defense"):
        emit("play_error", {"message": "相手の応答待ちです。"}, to=request.sid)
        return
    if game.get("pending_action"):
        emit("play_error", {"message": "効果の解決中です。"}, to=request.sid)
        return
    if game["turn_player_sid"] != request.sid:
        return

    phases = ["start", "main", "action", "set", "end"]
    current_idx = phases.index(game["phase"])

    if current_idx < 4:
        next_phase = phases[current_idx + 1]
        if next_phase == "action" and game["turn_count"] == 1:
            next_phase = "set"
        game["phase"] = next_phase
        if next_phase == "end":
            _trigger_turn_end_effects(room_id)
        if next_phase == "main":
            _trigger_main_start_effects(room_id)
    else:
        # ターン交代
        game["turn_count"] += 1
        players_sids = list(rooms_data[room_id]["players"].keys())
        game["turn_player_sid"] = (
            players_sids[1]
            if game["turn_player_sid"] == players_sids[0]
            else players_sids[0]
        )
        game["phase"] = "main" if game["turn_count"] <= 2 else "start"
        # ターン単位の記録をリセット
        game["used_this_turn"] = []
        game["color_calls_this_turn"] = 0
        for board in game["board"].values():
            for liver in board["livers"]:
                liver.pop("attacked_this_turn", None)
                liver.pop("replacement_used_this_turn", None)
                liver.pop("played_this_turn", None)
                liver.pop("all_colors", None)
                liver.pop("cannot_block", None)
                liver.pop("cannot_color_call", None)
                liver.pop("cannot_attack_or_color_call", None)
                liver.pop("immune_opp_log", None)
        if game["phase"] == "main":
            _trigger_main_start_effects(room_id)

    if game["phase"] == "start":
        active_sid = game["turn_player_sid"]
        opp_sid = opp_sid_of(room_id, active_sid)
        board, opp_board = game["board"][active_sid], game["board"][opp_sid]

        board["has_set_this_turn"] = False
        stood_indices = []
        for i, liver in enumerate(board["livers"]):
            if liver.get("frozen"):
                liver["frozen"] = False
            elif liver.get("state") != "stand":
                liver["state"] = "stand"
                stood_indices.append(i)
            liver["temp_power"] = 0
            liver.pop("cannot_action", None)
        for liver in opp_board["livers"]:
            liver["temp_power"] = 0
            liver.pop("cannot_action", None)

        draw_amount = 1 if len(board["hand"]) >= 5 else 5 - len(board["hand"])
        if draw_amount > len(board["deck"]):
            draw_amount = len(board["deck"])
        if draw_amount > 0:
            drawn = board["deck"][:draw_amount]
            board["hand"].extend(drawn)
            del board["deck"][:draw_amount]

        # タテになった時の効果
        for i in stood_indices:
            on_liver_stood(room_id, active_sid, i)

    process_pending_effects(room_id)
    check_channel_triggers(room_id)
    if check_game_end(room_id):
        return
    emit("game_state_updated", game, to=room_id)


def _trigger_turn_end_effects(room_id):
    """自分のターン終了時の効果（ライバー/チャンネル）をキューする。"""
    game = rooms_data[room_id]["game"]
    sid = game["turn_player_sid"]
    board = game["board"][sid]
    for i, liver in enumerate(list(board["livers"])):
        effects = [
            e
            for e in CARD_EFFECTS_DEF.get(liver["id"], [])
            if e.get("trigger") == "on_my_turn_end"
            and not (
                e.get("condition_state")
                and liver.get("state") != e["condition_state"]
            )
        ]
        if effects:
            enqueue_effects(
                room_id, sid, effects,
                card_name=card_info(liver["id"]).get("name", liver["id"]),
                source_liver_idx=i, source_card_id=liver["id"],
            )
    if board.get("channel"):
        effects = [
            e
            for e in CARD_EFFECTS_DEF.get(board["channel"], [])
            if e.get("trigger") == "on_my_turn_end"
        ]
        if effects:
            enqueue_effects(
                room_id, sid, effects,
                card_name=card_info(board["channel"]).get("name", board["channel"]),
                source_card_id=board["channel"],
            )


def _trigger_main_start_effects(room_id):
    """自分のメインフェイズ開始時の効果（ステージ）をキューする。"""
    game = rooms_data[room_id]["game"]
    sid = game["turn_player_sid"]
    board = game["board"][sid]
    for stage_id in board.get("stages", []):
        effects = [
            e
            for e in CARD_EFFECTS_DEF.get(stage_id, [])
            if e.get("trigger") == "on_main_phase_start"
        ]
        if effects:
            enqueue_effects(
                room_id, sid, effects,
                card_name=card_info(stage_id).get("name", stage_id),
                source_card_id=stage_id,
            )


@socketio.on("end_match")
def on_end_match(data):
    room_id = data.get("room_id")
    if room_id in rooms_data:
        for p in rooms_data[room_id]["players"].values():
            p["ready"] = False
        if "game" in rooms_data[room_id]:
            del rooms_data[room_id]["game"]
        emit(
            "match_ended",
            {"message": "対戦が終了しました。ロビーに戻ります。"},
            to=room_id,
        )
        emit("room_updated", rooms_data[room_id]["players"], to=room_id)


@socketio.on("resolve_target")
def on_resolve_target(data):
    room_id = data.get("room_id")
    target_idx = data.get("target_idx")
    sid = request.sid

    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    pending = game.get("pending_action")
    if not pending or pending["player_sid"] != sid:
        return
    if not isinstance(target_idx, int):
        return

    my_board = game["board"][sid]
    opp_sid = opp_sid_of(room_id, sid)
    opp_board = game["board"][opp_sid]
    target_type = pending.get("type")
    eff_type = pending.get("effect_type")
    val = pending.get("value", 0)
    conds = pending.get("conditions", {})
    ctx = pending.setdefault("context", {})
    filt = conditions_to_filter(conds)
    if (
        conds.get("bonus_condition") == "my_color_zone_5_plus"
        and conds.get("bonus_max_level") is not None
        and rainbow_count(my_board) >= 5
    ):
        filt["max_level"] = conds["bonus_max_level"]
    source_card_id = pending.get("source_card_id")
    is_valid = False
    keep_pending = False  # 複数選択の途中

    def liver_ok(owner_sid, idx):
        board = game["board"][owner_sid]
        if not (0 <= idx < len(board["livers"])):
            return False
        liver = board["livers"][idx]
        if conds.get("exclude_self") and owner_sid == sid and idx == pending.get("source_liver_idx"):
            return False
        if conds.get("condition_state") and liver.get("state") != conds["condition_state"]:
            return False
        if conds.get("condition_power_max") is not None and effective_power(game, owner_sid, idx) > conds["condition_power_max"]:
            return False
        if conds.get("condition_lacks_color") and conds["condition_lacks_color"] in liver_colors(game, owner_sid, idx):
            return False
        return matches_filter(liver["id"], filt, source_card_id)

    def card_ok(card_id):
        return matches_filter(card_id, filt, source_card_id)

    # ---------- 候補選択 ----------
    if target_type == "candidate_select":
        candidates = pending.get("candidates") or []
        if 0 <= target_idx < len(candidates):
            cand = candidates[target_idx]
            is_valid = _resolve_candidate(
                room_id, pending, cand, eff_type, conds, ctx
            )
            keep_pending = ctx.pop("_keep_pending", False)

    # ---------- 相手ライバー選択 ----------
    elif target_type == "opp_liver_select" and liver_ok(opp_sid, target_idx):
        t_liver = opp_board["livers"][target_idx]
        if eff_type == "modify_power":
            t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
        elif eff_type == "modify_power_and_restrict":
            t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
            t_liver["cannot_action"] = True
            t_liver["cannot_block"] = True
        elif eff_type == "modify_power_and_destroy_if_zero":
            t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
            if effective_power(game, opp_sid, target_idx) <= 0:
                if not t_liver.get("immune_opp_log"):
                    opp_board["log"].append(opp_board["livers"].pop(target_idx)["id"])
        elif eff_type == "send_to_log":
            if t_liver.get("immune_opp_log"):
                is_valid = False
                emit("play_error", {"message": "そのライバーは相手の効果でログに置かれません。"}, to=sid)
                return
            opp_board["log"].append(opp_board["livers"].pop(target_idx)["id"])
            if pending.get("remaining", 1) > 1 and opp_board["livers"]:
                pending["remaining"] -= 1
                keep_pending = True
        elif eff_type == "return_to_hand":
            opp_board["hand"].append(opp_board["livers"].pop(target_idx)["id"])
        elif eff_type == "send_to_set_or_log":
            popped = opp_board["livers"].pop(target_idx)["id"]
            if len(opp_board["set_zone"]) == 0:
                opp_board["set_zone"].append(popped)
            else:
                opp_board["log"].append(popped)
        elif eff_type == "freeze_stand":
            t_liver["frozen"] = True
        elif eff_type == "rest_and_freeze":
            t_liver["state"] = "rest"
            t_liver["frozen"] = True
        elif eff_type == "cannot_block":
            t_liver["cannot_block"] = True
        elif eff_type == "cannot_color_call":
            t_liver["cannot_color_call"] = True
        elif eff_type == "cannot_attack_or_color_call":
            t_liver["cannot_attack_or_color_call"] = True
        elif eff_type == "rest_opp_liver":
            t_liver["state"] = "rest"
        else:
            is_valid = False
            emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
            return
        is_valid = True

    # ---------- 自分ライバー選択 ----------
    elif target_type == "my_liver_select" and liver_ok(sid, target_idx):
        t_liver = my_board["livers"][target_idx]
        if eff_type == "modify_power":
            t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
        elif eff_type == "modify_power_conditional":
            base_power = card_info(t_liver["id"]).get("power") or 0
            if base_power >= conds.get("bonus_threshold", 99999):
                t_liver["temp_power"] += conds.get("bonus_value", val)
            else:
                t_liver["temp_power"] += val
        elif eff_type == "stand_target":
            stand_liver(room_id, sid, target_idx)
        elif eff_type == "gain_all_colors":
            t_liver["all_colors"] = True
        elif eff_type == "sacrifice_other_then":
            log_own_liver_by_effect(room_id, sid, target_idx)
            if conds.get("then_effects"):
                enqueue_effects(
                    room_id, sid, conds["then_effects"],
                    card_name=pending.get("card_name", ""),
                    source_card_id=source_card_id, context=dict(ctx),
                )
        elif eff_type == "return_to_deck_bottom_then_check":
            # NJ-BP01-092 チャンネル
            removed = my_board["livers"].pop(target_idx)
            my_board["deck"].append(removed["id"])
            ctx["spawn_level_exact"] = card_level(removed["id"]) + 1
            enqueue_effects(
                room_id, sid,
                [{
                    "type": "deck_top_to_log_check", "immediate": True,
                    "spawn_filter": {"type": "LIVER", "same_tag_as_source": True},
                    "context": {"spawn_level_exact": ctx["spawn_level_exact"]},
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=removed["id"],
            )
        elif eff_type == "log_own_then_spawn_from_hand":
            # NJ-BP01-121 チャンネル
            removed_id = log_own_liver_by_effect(room_id, sid, target_idx)
            enqueue_effects(
                room_id, sid,
                [{
                    "target": "candidate_select",
                    "type": "spawn_from_candidate",
                    "candidate_source": {
                        "source": "hand",
                        "filter": {
                            "type": "LIVER", "tag": "#Brown",
                            "level_exact": card_level(removed_id) + 1,
                        },
                    },
                    "spawn_state": "rest",
                    "message": "手札から登場させる#Brown のライバーを選んでください",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=source_card_id,
            )
        elif eff_type == "rest_cost_then_buff":
            # NJ-BP01-001 チャンネル: 味方をヨコにし、そのパワー分「剣持刀也」を強化
            t_liver["state"] = "rest"
            buff = effective_power(game, sid, target_idx)
            enqueue_effects(
                room_id, sid,
                [{
                    "target": "my_liver_select",
                    "type": "modify_power",
                    "value": buff,
                    "condition_name": "剣持刀也",
                    "message": "パワーを上げる「剣持刀也」を選んでください",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=source_card_id,
            )
            # 相手に自分のカラーを表にさせる（相手が選ぶ）
            enqueue_effects(
                room_id, opp_sid,
                [{
                    "target": "candidate_select",
                    "type": "flip_controller_color",
                    "candidate_source": {"source": "confirm", "options": []},
                    "message": "表にする相手（効果使用者）のカラーカードを選んでください",
                    "context": {"controller_sid": sid},
                    "build_options_for": "controller_hidden_colors",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=source_card_id,
            )
        elif eff_type == "rest_own_liver":
            # NJ-BP01-016: 相手が自分のタテのライバーをヨコにする
            t_liver["state"] = "rest"
        else:
            is_valid = False
            emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
            return
        is_valid = True

    # ---------- 相手カラー選択 ----------
    elif target_type == "opp_color_zone_select" and 0 <= target_idx < len(
        opp_board["color_zone"]
    ):
        c_card = opp_board["color_zone"][target_idx]
        if c_card["is_rainbow"]:
            emit("play_error", {"message": "虹エリアのカードは選べません。"}, to=sid)
            return
        if conds.get("require_hidden") and c_card["is_open"]:
            emit("play_error", {"message": "裏のカラーカードを選んでください。"}, to=sid)
            return
        was_open = c_card["is_open"]
        c_card["is_open"] = True
        if eff_type == "flip_and_check_declared":
            # NJ-BP01-011
            if not was_open and c_card["color"] == ctx.get("declared_color"):
                _, sidx, sliver = _source_liver(game, pending)
                if sliver is not None:
                    sliver["temp_power"] = sliver.get("temp_power", 0) + 2000
                    stand_liver(room_id, sid, sidx)
        elif eff_type == "flip_and_check_own_colors":
            # NJ-BP01-050/099
            _, sidx, sliver = _source_liver(game, pending)
            own_colors = (
                liver_colors(game, sid, sidx) if sidx is not None else []
            )
            if not was_open and c_card["color"] in own_colors and conds.get("then_effects"):
                enqueue_effects(
                    room_id, sid, conds["then_effects"],
                    card_name=pending.get("card_name", ""),
                    source_liver_idx=pending.get("source_liver_idx"),
                    source_card_id=source_card_id, context=dict(ctx),
                )
        elif eff_type == "open_then":
            if conds.get("then_effects"):
                enqueue_effects(
                    room_id, sid, conds["then_effects"],
                    card_name=pending.get("card_name", ""),
                    source_liver_idx=pending.get("source_liver_idx"),
                    source_card_id=source_card_id, context=dict(ctx),
                )
        if eff_type == "open_opp_color" and pending.get("remaining", 1) > 1:
            pending["remaining"] -= 1
            keep_pending = True
        is_valid = True

    # ---------- 自分ログ選択 ----------
    elif target_type == "my_log_select" and 0 <= target_idx < len(my_board["log"]):
        card_id = my_board["log"][target_idx]
        if eff_type == "spawn_from_log_lv_sum":
            if card_info(card_id).get("name") not in conds.get("spawn_names", []):
                emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
                return
            if card_info(card_id).get("type") != "LIVER":
                emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
                return
        elif not card_ok(card_id):
            emit("play_error", {"message": "条件に合致しない対象です。選び直すかキャンセルしてください。"}, to=sid)
            return
        if eff_type == "spawn_from_log":
            if len(my_board["livers"]) >= 5:
                emit("play_error", {"message": "フィールドが満員です。"}, to=sid)
                return
            my_board["log"].pop(target_idx)
            spawn_state = conds.get("spawn_state", "stand")
            if (
                conds.get("bonus_condition") == "my_color_zone_5_plus"
                and rainbow_count(my_board) >= 5
                and conds.get("bonus_spawn_state")
            ):
                spawn_state = conds["bonus_spawn_state"]
            spawn_liver(room_id, sid, card_id, state=spawn_state)
            spawns_left = ctx.get("spawns_left", 1) - 1
            if spawns_left > 0 and len(my_board["livers"]) < 5:
                ctx["spawns_left"] = spawns_left
                keep_pending = True
        elif eff_type == "spawn_from_log_lv_sum":
            # NJ-BP01-028: Lv合計4以下で2種まで
            used = ctx.get("lv_sum_used", 0) + card_level(card_id)
            if used > conds.get("lv_sum_max", 4):
                emit("play_error", {"message": "Lvの合計が上限を超えます。"}, to=sid)
                return
            if len(my_board["livers"]) >= 5:
                emit("play_error", {"message": "フィールドが満員です。"}, to=sid)
                return
            my_board["log"].pop(target_idx)
            spawn_liver(room_id, sid, card_id)
            ctx["lv_sum_used"] = used
            ctx.setdefault("spawned_names", []).append(card_info(card_id).get("name"))
            # まだ選べる候補があれば継続
            remaining_names = [
                n for n in conds.get("spawn_names", [])
                if n not in ctx["spawned_names"]
            ]
            if remaining_names and len(my_board["livers"]) < 5:
                conds["condition_name"] = None
                pending["conditions"] = dict(conds)
                pending["conditions"]["spawn_names"] = remaining_names
                keep_pending = True
        elif eff_type == "log_to_deck_bottom":
            my_board["deck"].append(my_board["log"].pop(target_idx))
            if pending.get("remaining", 1) > 1 and my_board["log"]:
                pending["remaining"] -= 1
                keep_pending = True
        elif eff_type == "send_log_to_deck_bottom_and_draw":
            my_board["deck"].append(my_board["log"].pop(target_idx))
            if my_board["deck"]:
                my_board["hand"].append(my_board["deck"].pop(0))
        elif eff_type == "cast_event_from_log_then_bottom":
            cast_event_from_log(room_id, sid, target_idx)
        elif eff_type == "log_to_hand":
            my_board["hand"].append(my_board["log"].pop(target_idx))
        elif eff_type == "spawn_stage_from_log":
            my_board["log"].pop(target_idx)
            _play_stage(room_id, sid, card_id)
        elif eff_type == "log_to_set":
            popped = my_board["log"].pop(target_idx)
            if my_board["set_zone"]:
                my_board["log"].append(my_board["set_zone"].pop(0))
            my_board["set_zone"].append(popped)
        else:
            emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
            return
        is_valid = True

    # ---------- 自分手札選択 ----------
    elif target_type == "my_hand_select" and 0 <= target_idx < len(my_board["hand"]):
        card_id = my_board["hand"][target_idx]
        if not card_ok(card_id):
            emit("play_error", {"message": "条件に合致しない対象です。選び直すかキャンセルしてください。"}, to=sid)
            return
        if eff_type == "spawn_from_hand":
            if len(my_board["livers"]) >= 5:
                emit("play_error", {"message": "フィールドが満員です。"}, to=sid)
                return
            my_board["hand"].pop(target_idx)
            spawn_liver(room_id, sid, card_id)
        elif eff_type == "discard_to_stand":
            my_board["log"].append(my_board["hand"].pop(target_idx))
            _, sidx, _ = _source_liver(game, pending)
            if sidx is not None:
                stand_liver(room_id, sid, sidx)
        elif eff_type == "discard_then":
            my_board["log"].append(my_board["hand"].pop(target_idx))
            if conds.get("then_effects"):
                enqueue_effects(
                    room_id, sid, conds["then_effects"],
                    card_name=pending.get("card_name", ""),
                    source_liver_idx=pending.get("source_liver_idx"),
                    source_card_id=source_card_id,
                    context={**ctx, "discarded_card_id": card_id},
                )
        elif eff_type == "discard_to_under_and_draw":
            discarded = my_board["hand"].pop(target_idx)
            _put_under(my_board, source_card_id, discarded)
            if my_board["deck"]:
                my_board["hand"].append(my_board["deck"].pop(0))
            _check_under_threshold(room_id, pending, conds)
        elif eff_type == "hand_to_deck_top":
            my_board["deck"].insert(0, my_board["hand"].pop(target_idx))
            if pending.get("remaining", 1) > 1 and my_board["hand"]:
                pending["remaining"] -= 1
                keep_pending = True
        elif eff_type == "hand_to_deck_bottom":
            my_board["deck"].append(my_board["hand"].pop(target_idx))
            if pending.get("remaining", 1) > 1 and my_board["hand"]:
                pending["remaining"] -= 1
                keep_pending = True
        elif eff_type == "spawn_stage_from_hand":
            my_board["hand"].pop(target_idx)
            _play_stage(room_id, sid, card_id)
        elif eff_type == "set_from_hand":
            popped = my_board["hand"].pop(target_idx)
            if my_board["set_zone"]:
                my_board["log"].append(my_board["set_zone"].pop(0))
            my_board["set_zone"].append(popped)
        elif eff_type == "return_set_to_hand_then_set":
            # NJ-BP01-062 の後段（手札→セット）
            popped = my_board["hand"].pop(target_idx)
            if my_board["set_zone"]:
                my_board["log"].append(my_board["set_zone"].pop(0))
            my_board["set_zone"].append(popped)
        else:
            emit("play_error", {"message": "条件に合致しない対象です。"}, to=sid)
            return
        is_valid = True

    if is_valid:
        if not keep_pending:
            process_pending_effects(room_id, advance=True)
        check_channel_triggers(room_id)
    else:
        emit(
            "play_error",
            {"message": "条件に合致しない対象です。選び直すかキャンセルしてください。"},
            to=sid,
        )
        return

    if check_game_end(room_id):
        return
    emit("game_state_updated", game, to=room_id)


def _play_stage(room_id, sid, card_id):
    """ステージを登場させる（既存ステージは下のカードごとログへ）。"""
    game = rooms_data[room_id]["game"]
    board = game["board"][sid]
    for old_id in board.get("stages", []):
        board["log"].append(old_id)
        for under_id in board.get("stage_under", {}).pop(old_id, []):
            board["log"].append(under_id)
    board["stages"] = [card_id]
    on_play = [
        e for e in CARD_EFFECTS_DEF.get(card_id, []) if e.get("trigger") == "on_play"
    ]
    if on_play:
        enqueue_effects(
            room_id, sid, on_play,
            card_name=card_info(card_id).get("name", card_id),
            source_card_id=card_id,
        )


def _bottom_deck_top_rest(board, ctx, keep_ids=()):
    """デッキ上確認で残ったカードをデッキの下へ送る。"""
    top_ids = ctx.get("deck_top_ids") or []
    rest = [cid for cid in top_ids if cid not in keep_ids]
    # デッキ上部から rest を取り除いて下へ（順序はそのまま）
    removed = []
    for cid in list(rest):
        if cid in board["deck"][: len(top_ids)]:
            board["deck"].remove(cid)
            removed.append(cid)
    board["deck"].extend(removed)


def _resolve_candidate(room_id, pending, cand, eff_type, conds, ctx):
    game = rooms_data[room_id]["game"]
    sid = pending["player_sid"]
    opp_sid = opp_sid_of(room_id, sid)
    board = game["board"][sid]
    source_card_id = pending.get("source_card_id")

    if eff_type == "confirm_to_hand_from_log":
        if cand.get("value") == "yes":
            cid = ctx.get("confirm_card_id")
            if cid in board["log"]:
                board["log"].remove(cid)
                board["hand"].append(cid)
        return True

    if eff_type == "flip_own_hidden_color":
        idx = cand.get("value")
        if isinstance(idx, int) and 0 <= idx < len(board["color_zone"]):
            board["color_zone"][idx]["is_open"] = True
            return True
        return False

    if eff_type == "flip_controller_color":
        controller_sid = ctx.get("controller_sid", sid)
        c_board = game["board"][controller_sid]
        idx = cand.get("value")
        if isinstance(idx, int) and 0 <= idx < len(c_board["color_zone"]):
            c_board["color_zone"][idx]["is_open"] = True
            return True
        return False

    if eff_type == "declare_color":
        ctx["declared_color"] = cand.get("value")
        enqueue_effects(
            room_id, sid,
            [{
                "target": "opp_color_zone_select",
                "type": "flip_and_check_declared",
                "require_hidden": True,
                "message": "表にする相手の裏のカラーカードを選んでください",
                "context": {"declared_color": cand.get("value")},
            }],
            card_name=pending.get("card_name", ""),
            source_liver_idx=pending.get("source_liver_idx"),
            source_card_id=source_card_id,
        )
        return True

    if eff_type == "replacement_discard_or_destroy":
        if cand.get("value") == "replace":
            enqueue_effects(
                room_id, sid,
                [{
                    "target": "candidate_select",
                    "type": "replacement_discard",
                    "candidate_source": {
                        "source": "hand",
                        "filter": {"tag": "#特異性"},
                    },
                    "message": "ログに置く手札の#特異性 を選んでください",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=source_card_id,
            )
        else:
            _finish_battle(
                room_id, ctx["battle_atk_sid"], ctx["battle_atk_idx"],
                ctx["battle_def_sid"], ctx["battle_def_idx"],
                ctx["battle_atk_power"], ctx["battle_def_power"],
            )
        return True

    if eff_type == "replacement_discard":
        cid = cand["card_id"]
        if cid in board["hand"]:
            board["hand"].remove(cid)
            board["log"].append(cid)
            return True
        return False

    if eff_type == "deck_top_reorder_choice":
        # NJ-BP01-110: 上5枚をそのまま上か下へ（並び替え順の選択は簡略化）
        amount = conds.get("amount", 5)
        if cand.get("value") == "bottom":
            top = board["deck"][:amount]
            del board["deck"][:amount]
            board["deck"].extend(top)
        return True

    if eff_type == "choose_hand_to_deck_zone":
        # NJ-BP01-117: 手札3枚をデッキの上か下へ
        zone = "hand_to_deck_bottom" if cand.get("value") == "bottom" else "hand_to_deck_top"
        enqueue_effects(
            room_id, sid,
            [{
                "type": zone,
                "target": "my_hand_select",
                "select_count": conds.get("select_count", 3),
                "message": "デッキに置く手札を選んでください",
            }],
            card_name=pending.get("card_name", ""),
            source_card_id=source_card_id,
        )
        return True

    if eff_type == "confirm_then":
        if cand.get("value") == "yes" and conds.get("then_effects"):
            enqueue_effects(
                room_id, sid, conds["then_effects"],
                card_name=pending.get("card_name", ""),
                source_liver_idx=pending.get("source_liver_idx"),
                source_card_id=source_card_id, context=dict(ctx),
            )
        return True

    if eff_type == "return_self_then_deck_top_spawn":
        # NJ-BP01-097/103/107
        if cand.get("value") == "yes":
            _, sidx, sliver = _source_liver(game, pending)
            if sidx is not None:
                removed = board["livers"].pop(sidx)
                board["hand"].append(removed["id"])
            enqueue_effects(
                room_id, sid,
                [{
                    "target": "candidate_select",
                    "type": "deck_top_spawn",
                    "candidate_source": {
                        "source": "deck_top", "amount": 3,
                        "filter": {"type": "LIVER", "tag": "#特異性", "max_level": 4},
                    },
                    "spawn_state": "rest",
                    "bottom_rest_on_cancel": True,
                    "message": "ヨコで登場させるLv4以下の#特異性 ライバーを選んでください",
                }],
                card_name=pending.get("card_name", ""),
                source_card_id=source_card_id,
            )
        return True

    if eff_type == "deck_top_to_hand":
        cid = cand["card_id"]
        if cid in board["deck"]:
            board["deck"].remove(cid)
            board["hand"].append(cid)
        if conds.get("rest_zone") != "deck_top":
            _bottom_deck_top_rest(board, ctx, keep_ids=(cid,))
        return True

    if eff_type == "deck_top_spawn":
        cid = cand["card_id"]
        if len(board["livers"]) >= 5:
            _bottom_deck_top_rest(board, ctx)
            return True
        if cid in board["deck"]:
            board["deck"].remove(cid)
        _bottom_deck_top_rest(board, ctx, keep_ids=(cid,))
        spawn_liver(room_id, sid, cid, state=conds.get("spawn_state", "stand"))
        return True

    if eff_type == "deck_top_to_set":
        cid = cand["card_id"]
        if cid in board["deck"]:
            board["deck"].remove(cid)
        _bottom_deck_top_rest(board, ctx, keep_ids=(cid,))
        if board["set_zone"]:
            board["log"].append(board["set_zone"].pop(0))
        board["set_zone"].append(cid)
        return True

    if eff_type == "deck_search_to_hand":
        cid = cand["card_id"]
        if cid in board["deck"]:
            board["deck"].remove(cid)
            board["hand"].append(cid)
            random.shuffle(board["deck"])
            return True
        return False

    if eff_type == "deck_search_spawn":
        cid = cand["card_id"]
        if cid in board["deck"]:
            board["deck"].remove(cid)
            random.shuffle(board["deck"])
            spawn_liver(room_id, sid, cid, state=conds.get("spawn_state", "stand"))
            return True
        return False

    if eff_type == "spawn_from_candidate":
        zone = cand["zone"]
        cid = cand["card_id"]
        if len(board["livers"]) >= 5:
            return True
        if cid in board.get(zone, []):
            board[zone].remove(cid)
            spawn_liver(room_id, sid, cid, state=conds.get("spawn_state", "stand"))
            return True
        return False

    if eff_type == "destroy_lower_power_of_two":
        owner = cand["owner_sid"]
        idx = cand["idx"]
        owner_board = game["board"][owner]
        if not (0 <= idx < len(owner_board["livers"])):
            return False
        power = effective_power(game, owner, idx)
        first = ctx.get("first_pick")
        if first is None:
            ctx["first_pick"] = {
                "owner_sid": owner, "idx": idx,
                "card_id": cand["card_id"], "power": power,
            }
            # 2体目選択のため候補を再構築して継続
            candidates, _ = build_candidates(room_id, pending, conds)
            pending["candidates"] = [
                c for c in candidates
                if not (c["owner_sid"] == owner and c["idx"] == idx)
            ]
            pending["message"] = "パワーが異なるライバーをもう1体選んでください"
            ctx["_keep_pending"] = True
            return True
        if power == first["power"]:
            return False
        # パワーの低い方をログへ
        picks = [
            (first["owner_sid"], first["idx"], first["power"]),
            (owner, idx, power),
        ]
        picks.sort(key=lambda p: p[2])
        lose_sid, lose_idx, _ = picks[0]
        lose_board = game["board"][lose_sid]
        if lose_idx < len(lose_board["livers"]):
            liver = lose_board["livers"][lose_idx]
            if lose_sid == opp_sid and liver.get("immune_opp_log"):
                return True
            lose_board["log"].append(lose_board["livers"].pop(lose_idx)["id"])
        return True

    if eff_type == "deck_top_distribute":
        # NJ-BP01-049/112: 1枚目=手札、2枚目=ログ or デッキ上、残りは上/下
        cid = cand["card_id"]
        step = ctx.get("distribute_step", 0)
        if cid in board["deck"]:
            board["deck"].remove(cid)
        if step == 0:
            board["hand"].append(cid)
            ctx["distribute_step"] = 1
            # 残りの候補で継続
            top_ids = [c for c in ctx.get("deck_top_ids", []) if c != cid]
            pending["candidates"] = [
                {"zone": "deck_top", "idx": i, "card_id": c,
                 "owner_sid": sid, "label": card_info(c).get("name", c)}
                for i, c in enumerate(top_ids)
            ]
            pending["message"] = conds.get("second_message", "次に選んでください")
            ctx["_keep_pending"] = True
            return True
        else:
            second_zone = conds.get("second_zone", "log")
            if second_zone == "log":
                board["log"].append(cid)
            elif second_zone == "deck_top":
                board["deck"].insert(0, cid)
            rest = [
                c for c in ctx.get("deck_top_ids", [])
                if c != cid and c in board["deck"]
            ]
            for c in rest:
                board["deck"].remove(c)
            if conds.get("rest_zone") == "deck_top":
                board["deck"][0:0] = rest
            else:
                board["deck"].extend(rest)
            return True

    return False


@socketio.on("cancel_pending_action")
def on_cancel_pending_action(data):
    room_id = data.get("room_id")
    sid = request.sid
    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        pending = game.get("pending_action")
        if pending and pending["player_sid"] == sid:
            # デッキ上確認系をキャンセルしたら、見たカードはデッキの下へ
            if pending.get("conditions", {}).get("bottom_rest_on_cancel"):
                _bottom_deck_top_rest(
                    game["board"][sid], pending.get("context", {})
                )
            process_pending_effects(room_id, advance=True)
            check_channel_triggers(room_id)
            if check_game_end(room_id):
                return
            emit("game_state_updated", game, to=room_id)


def init_db():
    with app.app_context():
        db.create_all()
        if os.path.exists("cards.json"):
            with open("cards.json", "r", encoding="utf-8") as f:
                cards_data = json.load(f)
                existing_ids = {c.id for c in Card.query.all()}
                for c in cards_data:
                    if c.get("id") in existing_ids:
                        continue
                    card = Card(
                        id=c.get("id"),
                        name=c.get("name"),
                        type=c.get("type"),
                        card_class=c.get("class"),
                        level=c.get("level"),
                        power=c.get("power"),
                        color=c.get("color"),
                        text=c.get("text"),
                        image_url=c.get("image_url"),
                        is_iris_one=c.get("is_iris_one", False),  # ★ここを追加！
                    )
                    db.session.add(card)
            db.session.commit()


if __name__ == "__main__":
    init_db()
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)
