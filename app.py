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
    return jsonify([c.to_dict() for c in cards])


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
# ★完全版：エフェクト・チェーン処理エンジン
# ==========================================
def process_pending_effects(room_id):
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    pending = game.get("pending_action")

    if (
        not pending
        or "effects_queue" not in pending
        or len(pending["effects_queue"]) == 0
    ):
        game["pending_action"] = None
        return

    sid = pending["player_sid"]
    opp_sid = [s for s in rooms_data[room_id]["players"].keys() if s != sid][0]
    next_effect = pending["effects_queue"].pop(0)

    target = next_effect.get("target")
    eff_type = next_effect.get("type")

    # --- 1. 即時処理（対象選択を必要としない全自動処理） ---
    if not target or target == "self" or target == "win_liver":
        if eff_type == "draw":
            amount = next_effect.get("amount", 1)
            for _ in range(amount):
                if len(game["board"][sid]["deck"]) > 0:
                    game["board"][sid]["hand"].append(game["board"][sid]["deck"].pop(0))
        elif eff_type == "open_both_color":
            for s in [sid, opp_sid]:
                for c in game["board"][s]["color_zone"]:
                    if not c["is_open"] and not c["is_rainbow"]:
                        c["is_open"] = True
                        break
        elif eff_type == "destroy_all_livers":
            for s in [sid, opp_sid]:
                for liver in game["board"][s]["livers"]:
                    game["board"][s]["log"].append(liver["id"])
                game["board"][s]["livers"] = []
        elif eff_type == "deck_to_log":
            amount = next_effect.get("amount", 1)
            for _ in range(amount):
                if len(game["board"][sid]["deck"]) > 0:
                    game["board"][sid]["log"].append(game["board"][sid]["deck"].pop(0))
        elif eff_type == "stand_self":
            if pending.get("source_liver_idx") is not None:
                idx = pending["source_liver_idx"]
                if 0 <= idx < len(game["board"][sid]["livers"]):
                    game["board"][sid]["livers"][idx]["state"] = "stand"
        elif eff_type == "shuffle_deck_top_to_log_spawn_or_cast":
            # NJ-BP01-055「霊の導き」: デッキをシャッフルし上から1枚をログへ。
            # 「椎名唯華」のライバーなら登場、#ゲーマー のイベントなら発動する。
            my_board = game["board"][sid]
            random.shuffle(my_board["deck"])
            if len(my_board["deck"]) > 0:
                top_id = my_board["deck"].pop(0)
                my_board["log"].append(top_id)
                info = load_cards_json_info().get(top_id, {})
                top_type = info.get("type")
                top_name = info.get("name")
                top_tags = info.get("tags", [])
                if top_type is None:
                    c_data = Card.query.get(top_id)
                    if c_data is not None:
                        top_type = c_data.type
                        top_name = c_data.name
                if top_type == "LIVER" and top_name == "椎名唯華":
                    if len(my_board["livers"]) < 5:
                        my_board["log"].remove(top_id)
                        my_board["livers"].append(
                            {"id": top_id, "state": "stand", "temp_power": 0}
                        )
                elif top_type == "EVENT" and "#ゲーマー" in top_tags:
                    cast_effects = [
                        e
                        for e in CARD_EFFECTS_DEF.get(top_id, [])
                        if e.get("trigger") == "on_play"
                    ]
                    if cast_effects:
                        pending["effects_queue"][0:0] = cast_effects

        process_pending_effects(room_id)
        return

    # --- 2. 対象選択処理（画面にメッセージを出して入力を待つ） ---
    if target in ["my_log_select", "my_hand_select"] and "spawn" in eff_type:
        if len(game["board"][sid]["livers"]) >= 5:
            process_pending_effects(room_id)
            return

    game["pending_action"].update(
        {
            "type": target,
            "effect_type": eff_type,
            "value": next_effect.get("value", 0),
            "message": next_effect.get("message", "対象を選んでください"),
            "conditions": next_effect,
        }
    )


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


def parse_card_colors(card):
    if card is None or not getattr(card, "color", None):
        return []
    return [c for c in card.color.replace(" ", "").split(",") if c]


def do_sp_call(game, attacker_sid, opp_sid, attacker_card):
    """SPコールの簡易自動処理。

    攻撃ライバーの色で相手の裏向きカラーカード1枚にコールする。
    色が一致する裏向きカードを優先して表にし、一致すれば虹エリア扱い
    (is_rainbow=True)にする。一致する裏向きが無ければ裏向きを1枚表にする
    (失敗扱い)。SPコールはブロッカー等で中止されない前提。
    """
    opp_board = game["board"][opp_sid]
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


def trigger_battle_win_effects(room_id, winner_sid, winner_card, winner_idx):
    """バトルに勝利しフィールドに残ったライバーの「バトル勝利時」効果を処理する。

    - type "sp_call" (target self) は SPコールとして即時自動処理する。
    - それ以外の on_battle_win 効果は従来どおり pending キューに積む。
    - 「4発の弾丸」(NJ-BP01-030) のようなステージの
      on_my_liver_battle_win / sp_call_to_hidden_color も、勝利ライバーが
      条件タグ (例: #弾丸) を持つ場合に SPコールとして発火させる。
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    loser_sid = [s for s in rooms_data[room_id]["players"].keys() if s != winner_sid][0]
    winner_board = game["board"][winner_sid]

    queued_effects = []
    if winner_card is not None and winner_card.id in CARD_EFFECTS_DEF:
        for eff in CARD_EFFECTS_DEF[winner_card.id]:
            if eff.get("trigger") != "on_battle_win":
                continue
            if eff.get("type") == "sp_call":
                do_sp_call(game, winner_sid, loser_sid, winner_card)
            else:
                queued_effects.append(eff)

    # ステージ側の「自分の #弾丸 ライバーがバトル勝利時」SPコール (NJ-BP01-030 等)
    winner_tags = get_card_tags(winner_card.id) if winner_card is not None else []
    for stage_id in winner_board.get("stages", []):
        for eff in CARD_EFFECTS_DEF.get(stage_id, []):
            if (
                eff.get("trigger") == "on_my_liver_battle_win"
                and eff.get("type") == "sp_call_to_hidden_color"
            ):
                need_tag = eff.get("condition_win_tag")
                if need_tag is None or need_tag in winner_tags:
                    do_sp_call(game, winner_sid, loser_sid, winner_card)

    if queued_effects:
        game["pending_action"] = {
            "player_sid": winner_sid,
            "card_name": winner_card.name if winner_card else "",
            "effects_queue": queued_effects.copy(),
            "source_liver_idx": winner_idx,
        }
        process_pending_effects(room_id)


def trigger_destroyed_in_battle_effects(room_id, destroyed_sid, destroyed_card_id):
    """バトルでログに置かれた時の効果 (on_destroyed_in_battle_in_opp_turn) を発火させる。

    NJ-SD02-011 (葛葉) 用: 相手ターン中に自ライバーがバトルでログに置かれた場合、
    その持ち主側に pending_action を設定し、既存の対象選択フローに乗せる。
    既に別の pending_action が進行中の場合は上書きしない (同時発火の連結は今後の課題)。
    """
    if room_id not in rooms_data or "game" not in rooms_data[room_id]:
        return
    game = rooms_data[room_id]["game"]
    # 「相手のターン中」= ターンプレイヤーが持ち主ではないこと
    if game.get("turn_player_sid") == destroyed_sid:
        return
    effects = [
        e
        for e in CARD_EFFECTS_DEF.get(destroyed_card_id, [])
        if e.get("trigger") == "on_destroyed_in_battle_in_opp_turn"
    ]
    if not effects:
        return
    if game.get("pending_action"):
        return
    destroyed_card = Card.query.get(destroyed_card_id)
    game["pending_action"] = {
        "player_sid": destroyed_sid,
        "card_name": destroyed_card.name if destroyed_card else destroyed_card_id,
        "effects_queue": effects.copy(),
    }
    process_pending_effects(room_id)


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

    - block: stand 状態のブロッカー持ちライバー。
      NJ-BP01-053 等で cannot_action が付いたライバーはブロッカーを
      発動できないため候補から除外する。
    - sacrifice: 攻撃（アタック）時のみ。condition_state（通常 rest）状態の
      sacrifice_self_to_cancel_attack 持ちライバーで、攻撃対象本人ではなく、
      攻撃対象の名前が exclude_attacked_name と一致しない場合に候補になる。
    """
    def_board = game["board"][def_sid]
    target_name = None
    if (
        action_type == "attack"
        and target_idx is not None
        and 0 <= target_idx < len(def_board["livers"])
    ):
        t_card = Card.query.get(def_board["livers"][target_idx]["id"])
        target_name = t_card.name if t_card else None

    options = []
    for idx, liver in enumerate(def_board["livers"]):
        card = Card.query.get(liver["id"])
        card_name = card.name if card else liver["id"]
        if (
            liver.get("state") == "stand"
            and not liver.get("cannot_action")
            and is_blocker_card(liver["id"])
        ):
            options.append(
                {
                    "kind": "block",
                    "liver_idx": idx,
                    "card_id": liver["id"],
                    "card_name": card_name,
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
                    }
                )
    return options


def resolve_battle(room_id, atk_sid, atk_idx, def_sid, def_idx):
    """ライバー同士のバトルを解決する（攻撃者は rest 化済みの前提）。

    パワーを比べ、低い方をログへ。同値は両方をログへ。
    フィールドに残った側の「バトル勝利時」効果と、相手ターン中にバトルで
    ログに置かれた側の効果（NJ-SD02-011 等）を従来どおり発火させる。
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
    attacker = atk_board["livers"][atk_idx]
    target = def_board["livers"][def_idx]
    attacker_card = Card.query.get(attacker["id"])
    target_card = Card.query.get(target["id"])
    atk_power = ((attacker_card.power or 0) if attacker_card else 0) + attacker.get(
        "temp_power", 0
    )
    def_power = ((target_card.power or 0) if target_card else 0) + target.get(
        "temp_power", 0
    )

    if atk_power > def_power:
        removed = def_board["livers"].pop(def_idx)
        def_board["log"].append(removed["id"])
        destroyed_id = removed["id"]
        # フィールドに残った攻撃側の「バトル勝利時」効果 (SPコール含む)
        trigger_battle_win_effects(room_id, atk_sid, attacker_card, atk_idx)
        # 相手ターン中にバトルでログに置かれた側の効果 (NJ-SD02-011 等)
        trigger_destroyed_in_battle_effects(room_id, def_sid, destroyed_id)
    elif atk_power < def_power:
        removed = atk_board["livers"].pop(atk_idx)
        atk_board["log"].append(removed["id"])
        # フィールドに残った防御側の「バトル勝利時」効果 (SPコール含む)
        # ※防御側の効果発火時は def_idx がそのまま残っている
        trigger_battle_win_effects(room_id, def_sid, target_card, def_idx)
        # 攻撃側は自分のターン中にログに置かれたので
        # on_destroyed_in_battle_in_opp_turn は発火しない
    else:
        # 同値: 両方をログに置く (勝者はいないので勝利時効果は発火しない)
        removed_def = def_board["livers"].pop(def_idx)
        def_board["log"].append(removed_def["id"])
        removed_atk = atk_board["livers"].pop(atk_idx)
        atk_board["log"].append(removed_atk["id"])
        # 防御側は相手ターン中にバトルでログに置かれたので効果が発火しうる
        trigger_destroyed_in_battle_effects(room_id, def_sid, removed_def["id"])


def resolve_color_call(room_id, atk_sid, atk_idx, def_sid, target_idx):
    """カラーコールを解決する（攻撃者は rest 化済みの前提）。

    対象カラーを表にし、攻撃ライバーの色と一致すれば虹エリア扱いにして
    「カラーコール成功時」効果を従来どおり発火させる。
    """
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
    attacker_colors = parse_card_colors(attacker_card)
    if target_color["color"] in attacker_colors:
        target_color["is_rainbow"] = True
        if attacker_card.id in CARD_EFFECTS_DEF:
            color_effects = [
                e
                for e in CARD_EFFECTS_DEF[attacker_card.id]
                if e.get("trigger") == "on_color_call_success"
            ]
            if color_effects:
                game["pending_action"] = {
                    "player_sid": atk_sid,
                    "card_name": attacker_card.name,
                    "effects_queue": color_effects.copy(),
                    "source_liver_idx": atk_idx,
                }
                process_pending_effects(room_id)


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
        # 防御側の応答待ちの間は新しいアクション宣言を受け付けない
        if game.get("pending_defense"):
            emit(
                "play_error",
                {"message": "相手の応答待ちです。"},
                to=sid,
            )
            return
        if game["turn_player_sid"] == sid and game["phase"] == "action":
            my_board = game["board"][sid]
            opp_sid = [s for s in rooms_data[room_id]["players"].keys() if s != sid][0]
            opp_board = game["board"][opp_sid]

            # --- サーバー側バリデーション ---
            if attacker_idx is None or not (
                0 <= attacker_idx < len(my_board["livers"])
            ):
                emit(
                    "play_error",
                    {"message": "攻撃するライバーが正しくありません。"},
                    to=sid,
                )
                return
            attacker = my_board["livers"][attacker_idx]

            # NJ-BP01-053 等の効果で「攻撃とカラーコールができない」ライバーは行動不可
            if attacker.get("cannot_action"):
                emit(
                    "play_error",
                    {
                        "message": "このライバーは効果により攻撃とカラーコールができません。"
                    },
                    to=sid,
                )
                return

            # ブロッカー / 身代わり（防御側の応答）は実装済み:
            # 検証を通過したら compute_defense_options で候補を計算し、
            # 候補がある場合は攻撃者だけを rest にして pending_defense を立て、
            # 防御側の選択 (resolve_defense イベント) を待つ。
            # 候補が無ければ従来どおり即時解決する。
            # ※SPコールはブロッカー等で中止されないため、この応答の対象にはならない。

            if action_type == "attack":
                if target_idx is None or not (
                    0 <= target_idx < len(opp_board["livers"])
                ):
                    emit(
                        "play_error",
                        {"message": "攻撃対象が正しくありません。"},
                        to=sid,
                    )
                    return
                target = opp_board["livers"][target_idx]
                # アタック対象は相手のヨコ (rest) ライバーのみ
                if target.get("state") != "rest":
                    emit(
                        "play_error",
                        {
                            "message": "攻撃できるのは相手のヨコのライバーだけです。"
                        },
                        to=sid,
                    )
                    return

            if action_type == "color_call":
                if target_idx is None or not (
                    0 <= target_idx < len(opp_board["color_zone"])
                ):
                    emit(
                        "play_error",
                        {"message": "カラーコールの対象が正しくありません。"},
                        to=sid,
                    )
                    return

            if action_type in ("attack", "color_call"):
                options = compute_defense_options(
                    game, opp_sid, action_type, target_idx
                )
                attacker["state"] = "rest"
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
                    emit("game_state_updated", game, to=room_id)
                    return
                if action_type == "attack":
                    resolve_battle(room_id, sid, attacker_idx, opp_sid, target_idx)
                else:
                    resolve_color_call(
                        room_id, sid, attacker_idx, opp_sid, target_idx
                    )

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
    # 応答できるのは防御側本人だけ。それ以外からの応答は無視する。
    if pending.get("defender_sid") != sid:
        return

    def_sid = sid
    atk_sid = pending["attacker_sid"]
    def_board = game["board"][def_sid]

    if choice == "none":
        # そのまま受ける: 元のアクションを解決する
        game["pending_defense"] = None
        if pending["action_type"] == "attack":
            resolve_battle(
                room_id,
                atk_sid,
                pending["attacker_idx"],
                def_sid,
                pending["target_idx"],
            )
        elif pending["action_type"] == "color_call":
            resolve_color_call(
                room_id,
                atk_sid,
                pending["attacker_idx"],
                def_sid,
                pending["target_idx"],
            )
    elif choice == "block":
        opt = next(
            (
                o
                for o in pending["options"]
                if o.get("kind") == "block" and o.get("liver_idx") == liver_idx
            ),
            None,
        )
        # 候補に含まれていたか＋対象の状態を現在値で再検証する
        if (
            opt is None
            or not isinstance(liver_idx, int)
            or not (0 <= liver_idx < len(def_board["livers"]))
        ):
            emit(
                "play_error",
                {"message": "ブロッカーの対象が正しくありません。"},
                to=sid,
            )
            return
        liver = def_board["livers"][liver_idx]
        if (
            liver["id"] != opt["card_id"]
            or liver.get("state") != "stand"
            or liver.get("cannot_action")
            or not is_blocker_card(liver["id"])
        ):
            emit(
                "play_error",
                {"message": "そのライバーはブロッカーを発動できません。"},
                to=sid,
            )
            return
        liver["state"] = "rest"
        game["pending_defense"] = None
        # カラーコールだった場合もカラーは開けず、攻撃者とバトルだけを行う
        resolve_battle(room_id, atk_sid, pending["attacker_idx"], def_sid, liver_idx)
    elif choice == "sacrifice":
        opt = next(
            (
                o
                for o in pending["options"]
                if o.get("kind") == "sacrifice" and o.get("liver_idx") == liver_idx
            ),
            None,
        )
        if (
            pending["action_type"] != "attack"
            or opt is None
            or not isinstance(liver_idx, int)
            or not (0 <= liver_idx < len(def_board["livers"]))
            or liver_idx == pending["target_idx"]
        ):
            emit(
                "play_error",
                {"message": "身代わりの対象が正しくありません。"},
                to=sid,
            )
            return
        liver = def_board["livers"][liver_idx]
        sac = find_effect(
            liver["id"], "on_other_attacked", "sacrifice_self_to_cancel_attack"
        )
        target_name = None
        t_idx = pending["target_idx"]
        if t_idx is not None and 0 <= t_idx < len(def_board["livers"]):
            t_card = Card.query.get(def_board["livers"][t_idx]["id"])
            target_name = t_card.name if t_card else None
        if (
            sac is None
            or liver["id"] != opt["card_id"]
            or liver.get("state") != sac.get("condition_state", "rest")
            or sac.get("exclude_attacked_name") == target_name
        ):
            emit(
                "play_error",
                {"message": "そのライバーは身代わりを発動できません。"},
                to=sid,
            )
            return
        removed = def_board["livers"].pop(liver_idx)
        def_board["log"].append(removed["id"])
        game["pending_defense"] = None
        # バトルは中止。攻撃者は rest のまま残り、勝敗効果は一切発火しない。
    else:
        emit(
            "play_error",
            {"message": "選択が正しくありません。"},
            to=sid,
        )
        return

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

    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        # 防御側の応答待ちの間はカードをプレイできない
        if game.get("pending_defense"):
            emit(
                "play_error",
                {"message": "相手の応答待ちです。"},
                to=sid,
            )
            return
        if game["turn_player_sid"] == sid and game["phase"] == "main":
            player_board = game["board"][sid]
            target_zone = (
                player_board["hand"]
                if from_zone == "hand"
                else player_board["set_zone"]
            )

            if 0 <= card_index < len(target_zone):
                card_id = target_zone[card_index]
                card_data = Card.query.get(card_id)
                cost = card_data.level if card_data.level else 0

                for f_idx in sorted(cost_field, reverse=True):
                    removed_liver = player_board["livers"].pop(f_idx)
                    player_board["log"].append(removed_liver["id"])

                played_card_id = None
                if from_zone == "hand":
                    indices_to_remove = sorted(
                        list(set(cost_hand + [card_index])), reverse=True
                    )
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

                if card_data.type == "LIVER":
                    player_board["livers"].append(
                        {"id": played_card_id, "state": "stand", "temp_power": 0}
                    )
                elif card_data.type == "STAGE":
                    player_board["stages"].append(played_card_id)
                else:
                    player_board["log"].append(played_card_id)

                game["pending_action"] = None
                if card_data.id in CARD_EFFECTS_DEF:
                    effects = [
                        e
                        for e in CARD_EFFECTS_DEF[card_data.id]
                        if e.get("trigger") == "on_play"
                    ]
                    if effects:
                        game["pending_action"] = {
                            "player_sid": sid,
                            "card_name": card_data.name,
                            "effects_queue": effects.copy(),
                        }
                        process_pending_effects(room_id)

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
    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        # 防御側の応答待ちの間はフェイズを進められない
        if game.get("pending_defense"):
            emit(
                "play_error",
                {"message": "相手の応答待ちです。"},
                to=request.sid,
            )
            return
        phases = ["start", "main", "action", "set", "end"]
        current_idx = phases.index(game["phase"])

        if current_idx < 4:
            next_phase = phases[current_idx + 1]
            if next_phase == "action" and game["turn_count"] == 1:
                next_phase = "set"
            game["phase"] = next_phase
        else:
            game["turn_count"] += 1
            players_sids = list(rooms_data[room_id]["players"].keys())
            game["turn_player_sid"] = (
                players_sids[1]
                if game["turn_player_sid"] == players_sids[0]
                else players_sids[0]
            )
            game["phase"] = "main" if game["turn_count"] <= 2 else "start"

        if game["phase"] == "start":
            active_sid = game["turn_player_sid"]
            opp_sid = [
                s for s in rooms_data[room_id]["players"].keys() if s != active_sid
            ][0]
            board, opp_board = game["board"][active_sid], game["board"][opp_sid]

            board["has_set_this_turn"] = False
            for liver in board["livers"]:
                if liver.get("frozen"):
                    liver["frozen"] = False
                else:
                    liver["state"] = "stand"
                liver["temp_power"] = 0
                # 「このターン中」の行動制限 (NJ-BP01-053 等) はターンが回ったら解除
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

        if check_game_end(room_id):
            return
        emit("game_state_updated", game, to=room_id)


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

    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        pending = game.get("pending_action")

        if pending and pending["player_sid"] == sid:
            my_board = game["board"][sid]
            opp_sid = [s for s in rooms_data[room_id]["players"].keys() if s != sid][0]
            opp_board = game["board"][opp_sid]

            target_type = pending.get("type")
            eff_type = pending.get("effect_type")
            val = pending.get("value", 0)
            conds = pending.get("conditions", {})
            is_valid = False

            if target_type == "opp_liver_select" and 0 <= target_idx < len(
                opp_board["livers"]
            ):
                t_liver = opp_board["livers"][target_idx]
                if eff_type == "modify_power":
                    t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
                elif eff_type == "modify_power_and_restrict":
                    # NJ-BP01-053: パワーを下げ、このターン中 攻撃/カラーコール不可にする
                    t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
                    t_liver["cannot_action"] = True
                elif eff_type == "modify_power_and_destroy_if_zero":
                    t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
                    c_data = Card.query.get(t_liver["id"])
                    if (c_data.power or 0) + t_liver["temp_power"] <= 0:
                        opp_board["log"].append(
                            opp_board["livers"].pop(target_idx)["id"]
                        )
                elif eff_type == "send_to_log":
                    opp_board["log"].append(opp_board["livers"].pop(target_idx)["id"])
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
                is_valid = True

            elif target_type == "my_liver_select" and 0 <= target_idx < len(
                my_board["livers"]
            ):
                t_liver = my_board["livers"][target_idx]
                if eff_type == "modify_power":
                    t_liver["temp_power"] = t_liver.get("temp_power", 0) + val
                elif eff_type == "modify_power_conditional":
                    c_data = Card.query.get(t_liver["id"])
                    if (c_data.power or 0) >= conds.get("bonus_threshold", 99999):
                        t_liver["temp_power"] += conds.get("bonus_value", val)
                    else:
                        t_liver["temp_power"] += val
                elif eff_type == "stand_target":
                    t_liver["state"] = "stand"
                is_valid = True

            elif target_type == "opp_color_zone_select" and 0 <= target_idx < len(
                opp_board["color_zone"]
            ):
                c_card = opp_board["color_zone"][target_idx]
                if eff_type == "open_opp_color" and not c_card["is_rainbow"]:
                    c_card["is_open"] = True
                is_valid = True

            elif target_type == "my_log_select" and 0 <= target_idx < len(
                my_board["log"]
            ):
                if eff_type == "spawn_from_log":
                    my_board["livers"].append(
                        {
                            "id": my_board["log"].pop(target_idx),
                            "state": conds.get("spawn_state", "stand"),
                            "temp_power": 0,
                        }
                    )
                elif eff_type == "log_to_deck_bottom":
                    my_board["deck"].append(my_board["log"].pop(target_idx))
                elif eff_type == "send_log_to_deck_bottom_and_draw":
                    my_board["deck"].append(my_board["log"].pop(target_idx))
                    if len(my_board["deck"]) > 0:
                        my_board["hand"].append(my_board["deck"].pop(0))
                is_valid = True

            elif target_type == "my_hand_select" and 0 <= target_idx < len(
                my_board["hand"]
            ):
                if eff_type == "spawn_from_hand":
                    my_board["livers"].append(
                        {
                            "id": my_board["hand"].pop(target_idx),
                            "state": "stand",
                            "temp_power": 0,
                        }
                    )
                elif eff_type == "discard_to_stand":
                    my_board["log"].append(my_board["hand"].pop(target_idx))
                    if pending.get("source_liver_idx") is not None:
                        idx = pending["source_liver_idx"]
                        if 0 <= idx < len(my_board["livers"]):
                            my_board["livers"][idx]["state"] = "stand"
                is_valid = True

            if is_valid:
                process_pending_effects(room_id)
            else:
                emit(
                    "play_error",
                    {
                        "message": "条件に合致しない対象です。選び直すかキャンセルしてください。"
                    },
                    to=sid,
                )
                return

        if check_game_end(room_id):
            return
        emit("game_state_updated", game, to=room_id)


@socketio.on("cancel_pending_action")
def on_cancel_pending_action(data):
    room_id = data.get("room_id")
    sid = request.sid
    if room_id in rooms_data and "game" in rooms_data[room_id]:
        game = rooms_data[room_id]["game"]
        pending = game.get("pending_action")
        if pending and pending["player_sid"] == sid:
            process_pending_effects(room_id)
            if check_game_end(room_id):
                return
            emit("game_state_updated", game, to=room_id)


def init_db():
    with app.app_context():
        db.create_all()
        if os.path.exists("cards.json") and Card.query.count() == 0:
            with open("cards.json", "r", encoding="utf-8") as f:
                cards_data = json.load(f)
                for c in cards_data:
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
