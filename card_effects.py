# ==========================================
# にじなな 汎用エフェクト・データベース (card_effects.py)
# ==========================================

CARD_EFFECTS_DEF = {
    # -------------------------
    # スターターデッキ1 (ソル)
    # -------------------------
    "NJ-SD01-001": [  # 月ノ美兎 (CHANNEL)
        {
            "trigger": "on_my_liver_battle_win",
            "condition_per_turn": 1,
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["RED", "GREEN"],
            "type": "cannot_color_call",
            "target": "opp_liver_select",
            "message": "このターン中カラーコールできない相手のライバーを選んでください",
        },
    ],
    "NJ-SD01-002": [  # 静凛 (ブロッカー)
        {"trigger": "on_attacked", "type": "blocker"}
    ],
    "NJ-SD01-004": [  # 静凛
        {
            "trigger": "on_play",
            "type": "spawn_from_hand",
            "target": "my_hand_select",
            "condition_max_level": 1,
            "condition_tag": "#JK",
            "bonus_condition": "my_color_zone_5_plus",
            "bonus_max_level": 2,
            "message": "【任意】手札から対象の「#JK」を選んで登場させてください",
        }
    ],
    "NJ-SD01-008": [  # 月ノ美兎
        {
            "trigger": "on_play",
            "type": "modify_power_conditional",
            "target": "my_liver_select",
            "exclude_self": True,
            "value": 3000,
            "bonus_threshold": 7000,
            "bonus_value": 5000,
            "message": "パワーを上げる自分のライバーを1枚選んでください",
        }
    ],
    "NJ-SD01-009": [  # 月ノ美兎
        {
            "trigger": "on_battle_win",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_level_exact": 0,
            "condition_tag": "#JK",
            "spawn_state": "rest",
            "message": "【任意】ログからLv0の「#JK」を選んでヨコで登場させてください",
        }
    ],
    "NJ-SD01-010": [  # 樋口楓
        {
            "trigger": "on_play",
            "type": "freeze_stand",
            "target": "opp_liver_select",
            "condition_state": "rest",
            "condition_max_level": 2,
            "message": "次のターンにタテにならない相手のヨコのライバー(Lv2以下)を選んでください",
        }
    ],
    "NJ-SD01-011": [  # 樋口楓
        {
            "trigger": "on_battle_win",
            "type": "sp_call",
            "target": "self",
            "message": "SPコール発動！(自動処理)",
        }
    ],
    "NJ-SD01-013": [  # 樋口楓
        {
            "trigger": "on_play",
            "type": "freeze_stand",
            "target": "opp_liver_select",
            "condition_state": "rest",
            "message": "次のターンにタテにならない相手のヨコのライバーを選んでください",
        }
    ],
    "NJ-SD01-014": [  # 筋肉愛
        {
            "trigger": "on_play",
            "type": "modify_power",
            "target": "my_liver_select",
            "value": 5000,
            "message": "パワー+5000する自分のライバーを選んでください",
        }
    ],
    "NJ-SD01-015": [  # 圧
        {
            "trigger": "on_play",
            "type": "send_to_log",
            "target": "opp_liver_select",
            "condition_state": "rest",
            "condition_max_level": 6,
            "message": "ログに置くLv6以下の相手のヨコのライバーを選んでください",
        }
    ],
    "NJ-SD01-016": [  # NEVER GLOW UP
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "condition_field_tag": "#JK",
            "condition_field_count": 3,
            "type": "modify_power",
            "target": "my_liver_select",
            "value": 1000,
            "message": "パワー+1000する自分のライバーを選んでください",
        }
    ],
    # -------------------------
    # スターターデッキ2 (ルナ)
    # -------------------------
    "NJ-SD02-001": [  # 葛葉 (CHANNEL)
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "deck_to_log",
            "amount": 1,
            "message": "デッキの上から1枚をログに置きました",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["BLUE", "PURPLE"],
            "type": "deck_to_log",
            "amount": 1,
            "message": "デッキの上から1枚をログに置きました",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["BLUE", "PURPLE"],
            "condition_my_log_20_plus": True,
            "type": "send_to_log",
            "target": "opp_liver_select",
            "condition_power_max": 4000,
            "message": "ログに置くパワー4000以下の相手のライバーを選んでください",
        },
    ],
    "NJ-SD02-002": [  # イブラヒム (ブロッカー)
        {"trigger": "on_attacked", "type": "blocker"}
    ],
    "NJ-SD02-004": [  # イブラヒム
        {
            "trigger": "on_play",
            "type": "modify_power_conditional",
            "target": "my_liver_select",
            "exclude_self": True,
            "value": 3000,
            "bonus_threshold": 7000,
            "bonus_value": 5000,
            "message": "パワーを上げる自分のライバーを1枚選んでください",
        }
    ],
    "NJ-SD02-005": [  # イブラヒム
        {
            "trigger": "on_play",
            "type": "reveal_top_buff_by_power_sum",
            "amount": 3,
            "message": "公開されたライバーのパワー合計分アップし、デッキ下へ送りました",
        }
    ],
    "NJ-SD02-006": [  # エクス・アルビオ
        {
            "trigger": "on_other_attacked",
            "exclude_attacked_name": "エクス・アルビオ",
            "type": "sacrifice_self_to_cancel_attack",
            "condition_state": "rest",
            "message": "【任意】このカードをログに置いて攻撃を無効にしますか？",
        }
    ],
    "NJ-SD02-007": [  # エクス・アルビオ
        {
            "trigger": "on_battle_win",
            "type": "sp_call",
            "target": "self",
            "message": "SPコール発動！(自動処理)",
        }
    ],
    "NJ-SD02-009": [  # エクス・アルビオ
        {
            "trigger": "on_battle_win",
            "condition_per_turn": 1,
            "condition_played_this_turn": True,
            "type": "discard_to_stand",
            "target": "my_hand_select",
            "message": "【任意】手札を1枚捨てて、このカードをタテにしますか？",
        }
    ],
    "NJ-SD02-011": [  # 葛葉
        {
            "trigger": "on_destroyed_in_battle_in_opp_turn",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_level_exact": 0,
            "condition_name": "葛葉",
            "message": "ログからLv0の「葛葉」を選んで登場させてください",
        }
    ],
    "NJ-SD02-013": [  # 葛葉
        {
            "trigger": "on_play",
            "condition_my_log_20_plus": True,
            "type": "modify_power",
            "target": "opp_liver_select",
            "value": -4000,
            "message": "パワーを-4000する相手のライバーを選んでください",
        },
        {
            "trigger": "on_play",
            "condition_my_log_20_plus": True,
            "type": "log_to_deck_bottom",
            "target": "my_log_select",
            "select_count": 2,
            "condition_max_level": 2,
            "message": "【任意】デッキの下に戻すLv2以下のライバーを2枚まで選んでください",
        },
    ],
    "NJ-SD02-014": [  # 遊戯開始
        {
            "trigger": "on_play",
            "type": "modify_power_and_destroy_if_zero",
            "target": "opp_liver_select",
            "condition_max_level": 5,
            "value": -10000,
            "message": "パワーを-10000するLv5以下の相手ライバーを選んでください",
        }
    ],
    "NJ-SD02-015": [  # 英雄の一撃
        {
            "trigger": "on_play",
            "type": "modify_power",
            "target": "opp_liver_select",
            "value": -3000,
            "message": "パワーを-3000する相手のライバーを選んでください",
        },
        {
            "trigger": "on_play",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_max_level": 2,
            "condition_name": "エクス・アルビオ",
            "spawn_state": "stand",
            "message": "【任意】ログからLv2以下の「エクス・アルビオ」を選んで登場させてください",
        },
    ],
    "NJ-SD02-016": [  # 吸血鬼の夜
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "absorb_deck_top",
            "amount": 1,
            "under_threshold": 3,
            "threshold_effects": [
                {"type": "send_stage_and_under_to_deck_bottom", "immediate": True},
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_max_level": 4,
                    "condition_name": "葛葉",
                    "message": "【任意】ログからLv4以下の「葛葉」を選んで登場させてください",
                },
            ],
            "message": "デッキからカードを下に置きました",
        },
    ],
    # -------------------------
    # スターターデッキ3 (コメット)
    # -------------------------
    "NJ-SD03-001": [  # 笹木咲 (CHANNEL)
        {
            "trigger": "on_my_liver_destroyed_in_opp_turn",
            "condition_per_turn": 1,
            "type": "absorb_destroyed_liver",
            "under_threshold": 3,
            "threshold_effects": [
                {"type": "send_under_to_deck_bottom_and_draw_to_5", "immediate": True}
            ],
            "message": "破壊されたライバーをこのカードの下に置きました",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["LIGHTBLUE"],
            "type": "draw_to_5",
            "message": "手札が5枚になるようドローしました",
        },
    ],
    "NJ-SD03-003": [  # 笹木咲 (ブロッカー)
        {"trigger": "on_attacked", "type": "blocker"}
    ],
    "NJ-SD03-004": [  # 笹木咲
        {
            "trigger": "on_play",
            "type": "modify_power_conditional",
            "target": "my_liver_select",
            "exclude_self": True,
            "value": 3000,
            "bonus_threshold": 7000,
            "bonus_value": 5000,
            "message": "パワーを上げる自分のライバーを1枚選んでください",
        }
    ],
    "NJ-SD03-005": [  # 笹木咲
        {
            "trigger": "on_play",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_same_tags_as_self": True,
            "condition_max_level": 1,
            "bonus_condition": "my_color_zone_5_plus",
            "base_spawn_state": "rest",
            "bonus_spawn_state": "stand",
            "message": "【任意】ログから対象のライバーを選んで登場させてください",
        }
    ],
    "NJ-SD03-006": [  # 本間ひまわり
        {
            "trigger": "on_stand",
            "type": "draw",
            "amount": 1,
            "message": "カードを1枚引きました",
        }
    ],
    "NJ-SD03-007": [  # 本間ひまわり
        {
            "trigger": "on_play",
            "condition_my_color_zone_5_plus": True,
            "type": "draw",
            "amount": 1,
            "message": "カラーが5枚以上なのでカードを1枚引きました",
        }
    ],
    "NJ-SD03-009": [  # 本間ひまわり
        {
            "trigger": "on_battle_win",
            "condition_played_this_turn": True,
            "type": "stand_self",
            "message": "登場したターンなのでタテになります",
        }
    ],
    "NJ-SD03-011": [  # 魔界ノりりむ
        {
            "trigger": "on_battle_win",
            "type": "sp_call",
            "target": "self",
            "message": "SPコール発動！(自動処理)",
        }
    ],
    "NJ-SD03-013": [  # 魔界ノりりむ
        {
            "trigger": "on_battle_win",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_level_exact": 0,
            "condition_tag": "#ゲーマー",
            "spawn_state": "rest",
            "message": "【任意】ログからLv0の「#ゲーマー」を選んでヨコで登場させてください",
        }
    ],
    "NJ-SD03-014": [  # ばぁっ！
        {
            "trigger": "on_play",
            "type": "send_to_set_or_log",
            "target": "opp_liver_select",
            "condition_max_level": 5,
            "message": "セットまたはログに置くLv5以下の相手ライバーを選んでください",
        }
    ],
    "NJ-SD03-015": [  # 怒りの台パン
        {
            "trigger": "on_play",
            "type": "destroy_all_livers",
            "message": "すべてのライバーをログに置きました！",
        }
    ],
    "NJ-SD03-016": [  # リロードポイント
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "discard_to_under_and_draw",
            "target": "my_hand_select",
            "under_threshold": 3,
            "threshold_effects": [
                {"type": "send_stage_and_under_to_deck_bottom", "immediate": True},
                {"type": "draw", "amount": 1, "immediate": True},
            ],
            "message": "手札を1枚選んで下に置き、1枚引いてください",
        },
    ],
    # -------------------------
    # スターターデッキ4 (ステラ)
    # -------------------------
    "NJ-SD04-001": [  # 加賀美ハヤト (CHANNEL)
        {
            "trigger": "on_my_turn_end",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "相手に自分の裏カラーを表にさせて、Lv1以下をタテにする", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {
                    "target": "candidate_select",
                    "type": "flip_own_hidden_color",
                    "candidate_source": {"source": "confirm", "options": []},
                    "build_options_for": "own_hidden_colors",
                    "message": "表にする自分の裏のカラーカードを選んでください",
                },
                {
                    "target": "my_liver_select",
                    "type": "stand_target",
                    "condition_max_level": 1,
                    "message": "タテにする自分のLv1以下のライバーを選んでください",
                },
            ],
            "message": "加賀美ハヤトのターン終了時効果を発動しますか？",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["ORANGE", "BLUE"],
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        },
    ],
    "NJ-SD04-002": [  # 加賀美ハヤト (ブロッカー)
        {"trigger": "on_attacked", "type": "blocker"}
    ],
    "NJ-SD04-005": [  # 加賀美ハヤト
        {
            "trigger": "on_color_call_success",
            "condition_per_turn": 1,
            "condition_opp_all_color_open": True,
            "type": "stand_target",
            "target": "my_liver_select",
            "exclude_name": "加賀美ハヤト",
            "condition_same_tags_as_self": True,
            "message": "【任意】タテにする対象のライバーを選んでください",
        }
    ],
    "NJ-SD04-007": [  # 葉加瀬冬雪
        {
            "trigger": "on_play",
            "type": "modify_power_conditional",
            "target": "my_liver_select",
            "exclude_self": True,
            "value": 3000,
            "bonus_threshold": 7000,
            "bonus_value": 5000,
            "message": "パワーを上げる自分のライバーを1枚選んでください",
        }
    ],
    "NJ-SD04-008": [  # 葉加瀬冬雪
        {
            "trigger": "on_battle_win",
            "type": "sp_call",
            "target": "self",
            "message": "SPコール発動！(自動処理)",
        }
    ],
    "NJ-SD04-009": [  # 葉加瀬冬雪
        {
            "trigger": "on_color_call_success",
            "condition_per_turn": 1,
            "type": "cast_event_from_log_then_bottom",
            "target": "my_log_select",
            "condition_max_level": 2,
            "condition_tag": "#エンカウンター",
            "condition_card_type": "EVENT",
            "message": "【任意】ログから発動するLv2以下の「#エンカウンター」イベントを選んでください",
        }
    ],
    "NJ-SD04-011": [  # 夜見れな
        {
            "trigger": "on_stand",
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        }
    ],
    "NJ-SD04-012": [  # 夜見れな
        {
            "trigger": "on_play",
            "type": "open_both_color",
            "message": "お互いのカラーを1枚ずつ表にします",
        }
    ],
    "NJ-SD04-013": [  # 夜見れな
        {
            "trigger": "on_destroyed_in_battle_in_opp_turn",
            "type": "deck_top_spawn",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_top",
                "amount": 3,
                "filter": {"type": "LIVER", "same_tag_as_source": True, "max_level": 2},
            },
            "spawn_state": "rest",
            "bottom_rest_on_cancel": True,
            "message": "デッキから対象のライバーを選んでヨコで登場させてください",
        }
    ],
    "NJ-SD04-014": [  # スリープ交換
        {
            "trigger": "on_play",
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        },
        {
            "trigger": "on_play",
            "condition_opp_all_color_open": True,
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_same_tags_as_self": True,
            "condition_max_level": 1,
            "spawn_state": "rest",
            "message": "【任意】ログから対象のライバーを選んでヨコで登場させてください",
        },
    ],
    "NJ-SD04-015": [  # 大爆発
        {
            "trigger": "on_play",
            "type": "return_to_hand",
            "target": "opp_liver_select",
            "condition_max_level": 5,
            "message": "手札に戻すLv5以下の相手ライバーを選んでください",
        }
    ],
    "NJ-SD04-016": [  # アンコールステージ
        {
            "trigger": "on_my_liver_color_call_success",
            "condition_field_tag": "#エンカウンター",
            "condition_opp_all_color_open": True,
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "ステージをログに置いて登場させる", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {"type": "log_stage_self", "immediate": True},
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_max_level": 3,
                    "condition_tag": "#エンカウンター",
                    "message": "ログからLv3以下の#エンカウンター ライバーを選んで登場させてください",
                },
            ],
            "message": "アンコールステージをログに置いて、ログからライバーを登場させますか？",
        }
    ],
    # -------------------------
    # ブースターパック1
    # -------------------------
    "NJ-BP01-001": [  # 剣持刀也 (CHANNEL)
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "rest_cost_then_buff",
            "target": "my_liver_select",
            "condition_tag": "#弾丸",
            "exclude_name": "剣持刀也",
            "message": "ヨコにする「剣持刀也」以外の#弾丸 ライバーを選んでください",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["PURPLE"],
            "type": "freeze_stand",
            "target": "opp_liver_select",
            "condition_state": "rest",
            "message": "次のスタートフェイズにタテにならない相手のヨコのライバーを選んでください",
        },
    ],
    "NJ-BP01-003": [  # 家長むぎ
        {
            "trigger": "on_play",
            "type": "deck_top_to_hand",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_top",
                "amount": 3,
                "filter": {"type": "LIVER", "tag": "#弾丸"},
            },
            "bottom_rest_on_cancel": True,
            "message": "デッキから「#弾丸」を持つカードを選んで手札に加えてください",
        }
    ],
    "NJ-BP01-006": [  # 剣持刀也
        {
            "trigger": "on_other_attacked",
            "exclude_attacked_name": "剣持刀也",
            "type": "sacrifice_self_to_cancel_attack",
            "condition_state": "rest",
            "message": "【任意】このカードをログに置いて攻撃を無効にしますか？",
        }
    ],
    "NJ-BP01-007": [  # 剣持刀也
        {
            "trigger": "on_destroyed_in_battle_in_opp_turn",
            "condition_my_log_tag_count": {"tag": "#弾丸", "count": 4},
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        }
    ],
    "NJ-BP01-009": [  # 剣持刀也
        {
            "trigger": "on_play",
            "condition_my_log_has_names": ["家長むぎ", "伏見ガク", "夕陽リリ"],
            "type": "gain_all_colors_this_turn",
            "target": "self",
            "message": "条件を満たしたため、すべての色を得ました！",
        }
    ],
    "NJ-BP01-016": [  # 月ノ美兎
        {
            "trigger": "on_stand",
            "player": "opponent",
            "type": "rest_own_liver",
            "target": "my_liver_select",
            "condition_state": "stand",
            "message": "月ノ美兎の効果: ヨコにする自分のタテのライバーを1枚選んでください",
        }
    ],
    "NJ-BP01-021": [  # 伏見ガク
        {
            "trigger": "on_my_liver_battle_win",
            "exclude_win_name": "伏見ガク",
            "condition_win_tag": "#弾丸",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "自身と手札1枚をログに置いて登場させる", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {
                    "type": "discard_then",
                    "target": "my_hand_select",
                    "then_effects": [
                        {"type": "log_self", "immediate": True},
                        {
                            "type": "spawn_from_log",
                            "target": "my_log_select",
                            "condition_max_level": 4,
                            "condition_name": "剣持刀也",
                            "message": "ログからLv4以下の「剣持刀也」を選んで登場させてください",
                        },
                    ],
                    "message": "ログに置く手札を1枚選んでください",
                }
            ],
            "message": "伏見ガクの効果を発動しますか？",
        }
    ],
    "NJ-BP01-023": [  # 夕陽リリ
        {
            "trigger": "on_my_liver_battle_win",
            "condition_per_turn": 1,
            "exclude_win_name": "夕陽リリ",
            "condition_win_tag": "#弾丸",
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "相手のカラーカードを1枚選んで表にしてください",
        }
    ],
    "NJ-BP01-030": [  # 4発の弾丸
        {
            "trigger": "on_my_liver_battle_win",
            "condition_per_turn": 1,
            "condition_win_tag": "#弾丸",
            "type": "sp_call_to_hidden_color",
            "target": "win_liver",
            "message": "SPコール発動！(自動処理)",
        }
    ],
    "NJ-BP01-032": [  # 椎名唯華 (CHANNEL)
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["RED", "ORANGE", "LIGHTBLUE"],
            "type": "deck_top_to_log_check",
            "immediate": True,
            "shuffle": True,
            "cast_event_tag": "#ゲーマー",
            "message": "デッキをシャッフルし、上から1枚をログに置きました",
        }
    ],
    "NJ-BP01-033": [  # 赤羽葉子
        {
            "trigger": "on_play",
            "type": "send_log_to_deck_bottom_and_draw",
            "target": "my_log_select",
            "condition_tag": "#ゲーマー",
            "condition_card_type": "EVENT",
            "message": "【任意】ログから「#ゲーマー」のイベントをデッキ下に戻して1枚引きますか？",
        }
    ],
    "NJ-BP01-034": [  # 赤羽葉子
        {"trigger": "on_attacked", "type": "blocker"},
    ],
    "NJ-BP01-035": [  # 赤羽葉子
        # ■このカードがバトルによってログに置かれた時、自分のログにLv3以下の
        # #ゲーマー を持つイベント1枚を発動してもよい。その後、発動したイベントを
        # デッキの下に置く。
        {
            "trigger": "on_destroyed_in_battle",
            "type": "cast_event_from_log_then_bottom",
            "target": "my_log_select",
            "condition_max_level": 3,
            "condition_tag": "#ゲーマー",
            "condition_card_type": "EVENT",
            "message": "【任意】ログから発動するLv3以下の「#ゲーマー」イベントを選んでください",
        }
    ],
    "NJ-BP01-041": [  # 椎名唯華
        # 常時効果: ■このカードと同じ#を持つイベントを発動する際、
        # フィールドのこのカードは2枚分のコストにできる。
        # (コスト計算側での参照用に passive として定義。コスト処理への組み込みは今後)
        {
            "trigger": "passive",
            "type": "double_cost_for_same_tag_event",
            "message": "このカードと同じ#を持つイベントのコストとして2枚分にできる",
        }
    ],
    "NJ-BP01-053": [  # 赤羽葉子のこわいはなし
        {
            "trigger": "on_play",
            "type": "modify_power_and_restrict",
            "target": "opp_liver_select",
            "value": -2000,
            "message": "パワー-2000し、攻撃とカラーコールをできなくする相手のライバーを選んでください",
        }
    ],
    "NJ-BP01-055": [  # 霊の導き
        {
            "trigger": "on_play",
            "type": "shuffle_deck_top_to_log_spawn_or_cast",
            "message": "デッキをシャッフルし、上から1枚をログに置きました",
        }
    ],
    "NJ-BP01-043": [  # 椎名唯華
        {
            "trigger": "on_play",
            "type": "deck_top_to_log_check",
            "immediate": True,
            "shuffle": True,
            "cast_event_tag": "#ゲーマー",
            "else_effects": [
                {
                    "type": "log_to_hand",
                    "target": "my_log_select",
                    "condition_name": "霊の導き",
                    "condition_card_type": "EVENT",
                    "message": "【任意】手札に加える「霊の導き」を選んでください",
                }
            ],
            "message": "デッキをシャッフルし、上から1枚をログに置きました",
        }
    ],
    "NJ-BP01-054": [  # 憑依バトル
        {
            "trigger": "on_play",
            "type": "destroy_lower_power_of_two",
            "target": "candidate_select",
            "candidate_source": {"source": "any_liver", "filter": {"type": "LIVER"}},
            "select_count": 2,
            "condition_different_power": True,
            "message": "パワーが異なるライバーを2体選んでください(低い方がログへ)",
        }
    ],
    "NJ-BP01-059": [  # 必中必殺
        {
            "trigger": "on_play",
            "type": "send_to_log",
            "target": "opp_liver_select",
            "select_count": 3,
            "message": "ログに置く相手のライバーを3体選んでください",
        }
    ],
    # -------------------------
    # BP01 ソル
    # -------------------------
    "NJ-BP01-002": [  # でびでび・でびる (CHANNEL)
        # カラーコール中止は compute_defense_options で実装
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["PURPLE"],
            "type": "deck_search_spawn",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_search",
                "filter": {"type": "LIVER", "name": "でびでび・でびる", "max_level": 1},
            },
            "message": "【任意】デッキから登場させるLv1以下の「でびでび・でびる」を選んでください",
        },
    ],
    "NJ-BP01-008": [  # 剣持刀也
        {
            "trigger": "on_battle_win",
            "type": "stand_target",
            "target": "my_liver_select",
            "condition_tag": "#弾丸",
            "exclude_name": "剣持刀也",
            "message": "タテにする「剣持刀也」以外の#弾丸 ライバーを選んでください",
        }
    ],
    "NJ-BP01-011": [  # シェリン・バーガンディ
        {
            "trigger": "on_play",
            "type": "declare_color",
            "target": "candidate_select",
            "candidate_source": {"source": "colors"},
            "message": "色を1つ宣言してください",
        }
    ],
    "NJ-BP01-012": [  # 鷹宮リオン
        {
            "trigger": "on_play",
            "type": "deck_top_to_hand",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_top", "amount": 3,
                "filter": {"tags_any": ["#お嬢様", "#ふわふわ"]},
            },
            "bottom_rest_on_cancel": True,
            "message": "【任意】手札に加える#お嬢様 か#ふわふわ のカードを選んでください",
        }
    ],
    "NJ-BP01-013": [  # 鷹宮リオン（攻撃された味方+1000は宣言処理で自動）
        {"trigger": "passive", "type": "attacked_ally_buff_1000_once_per_turn"},
    ],
    "NJ-BP01-014": [  # 鷹宮リオン
        {
            "trigger": "on_play",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "他の味方をログに置いて相手をログに置く", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {
                    "type": "sacrifice_other_then",
                    "target": "my_liver_select",
                    "exclude_self": True,
                    "message": "ログに置くこのカード以外の自分のライバーを選んでください",
                    "then_effects": [
                        {
                            "type": "send_to_log",
                            "target": "opp_liver_select",
                            "condition_max_level": 2,
                            "condition_state": "rest",
                            "message": "ログに置く相手のLv2以下のヨコのライバーを選んでください",
                        }
                    ],
                }
            ],
            "message": "鷹宮リオンの登場時効果を発動しますか？",
        }
    ],
    "NJ-BP01-015": [  # 鷹宮リオン（防御応答で実装）
        {"trigger": "passive", "type": "sacrifice_other_to_cancel_attack_once"},
    ],
    "NJ-BP01-019": [  # でびでび・でびる
        {
            "trigger": "on_logged_by_own_effect",
            "type": "rest_and_freeze",
            "target": "opp_liver_select",
            "message": "ヨコにして次のスタートフェイズにタテにならなくする相手のライバーを選んでください",
        }
    ],
    "NJ-BP01-020": [  # でびでび・でびる
        {
            "trigger": "on_play",
            "type": "stand_self_and_buff",
            "target": "self",
            "value": 2000,
            "message": "タテになり、パワー+2000しました",
        }
    ],
    "NJ-BP01-025": [  # レン ゾット
        {"trigger": "on_attacked", "type": "blocker"},
    ],
    "NJ-BP01-026": [  # レン ゾット
        {
            "trigger": "on_play",
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_tag": "#ふわふわ",
            "condition_card_type": "LIVER",
            "condition_max_level": 1,
            "spawn_state": "rest",
            "bonus_rainbow_min": 6,
            "bonus_spawn_count": 3,
            "message": "【任意】ログからヨコで登場させるLv1以下の#ふわふわ ライバーを選んでください",
        }
    ],
    "NJ-BP01-027": [  # 寝かしつけ
        {
            "trigger": "on_play",
            "type": "freeze_stand",
            "target": "opp_liver_select",
            "condition_state": "rest",
            "message": "次のスタートフェイズにタテにならなくする相手のヨコのライバーを選んでください",
        }
    ],
    "NJ-BP01-028": [  # 月夜にかかる魔法
        {
            "trigger": "on_play",
            "condition_my_log_20_plus": True,
            "type": "spawn_from_log_lv_sum",
            "target": "my_log_select",
            "spawn_names": ["でびでび・でびる", "鷹宮リオン"],
            "lv_sum_max": 4,
            "message": "【任意】ログから登場させるライバーを選んでください（Lv合計4以下、各1枚まで）",
        }
    ],
    "NJ-BP01-029": [  # あくまのす
        {
            "trigger": "on_my_liver_destroyed_in_opp_turn",
            "condition_destroyed_name": "でびでび・でびる",
            "type": "absorb_destroyed_liver",
            "under_threshold": 3,
            "threshold_effects": [
                {"type": "log_stage_self", "immediate": True},
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_name": "でびでび・でびる",
                    "condition_card_type": "LIVER",
                    "condition_max_level": 3,
                    "spawn_state": "rest",
                    "message": "ログからヨコで登場させるLv3以下の「でびでび・でびる」を選んでください",
                },
            ],
            "message": "破壊された「でびでび・でびる」をこのカードの下に置きました",
        }
    ],
    # -------------------------
    # BP01 ルナ
    # -------------------------
    "NJ-BP01-031": [  # イブラヒム (CHANNEL)
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "spawn_stage_from_hand",
            "target": "my_hand_select",
            "condition_name": "熱き勝負師たち",
            "condition_card_type": "STAGE",
            "message": "【任意】手札から登場させる「熱き勝負師たち」を選んでください",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["LIGHTBLUE"],
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_same_level",
            "then_effects": [
                {
                    "type": "send_to_log",
                    "target": "opp_liver_select",
                    "condition_power_max": 8000,
                    "condition_state": "rest",
                    "message": "ログに置く相手のパワー8000以下のヨコのライバーを選んでください",
                }
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        },
    ],
    "NJ-BP01-036": [  # イブラヒム
        {
            "trigger": "on_play",
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "any_not_level_3",
            "then_effects": [{"type": "log_self", "immediate": True}],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        }
    ],
    "NJ-BP01-038": [  # イブラヒム
        {
            "trigger": "on_play",
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_same_level",
            "then_effects": [
                {
                    "type": "open_opp_color",
                    "target": "opp_color_zone_select",
                    "message": "表にする相手のカラーカードを選んでください",
                },
                {
                    "type": "gain_all_colors",
                    "target": "my_liver_select",
                    "condition_tag": "#勝負師",
                    "message": "すべての色を得る自分の#勝負師 ライバーを選んでください",
                },
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        }
    ],
    "NJ-BP01-039": [  # イブラヒム
        {
            "trigger": "on_play",
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_same_level",
            "then_effects": [
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_tag": "#勝負師",
                    "condition_card_type": "LIVER",
                    "condition_max_level": 3,
                    "spawn_state": "rest",
                    "message": "【任意】ログからヨコで登場させるLv3以下の#勝負師 ライバーを選んでください",
                }
            ],
            "else_effects": [
                {
                    "type": "open_opp_color",
                    "target": "opp_color_zone_select",
                    "message": "表にする相手のカラーカードを選んでください",
                }
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        }
    ],
    "NJ-BP01-040": [  # 葛葉
        {
            "trigger": "on_play",
            "condition_my_log_20_plus": True,
            "type": "sp_call_self",
            "target": "self",
            "message": "SPコールしました",
        }
    ],
    "NJ-BP01-045": [  # 早瀬走
        {
            "trigger": "on_color_call_success",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "このカードをログに置いて味方をタテにする", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {"type": "log_self", "immediate": True},
                {
                    "type": "stand_target",
                    "target": "my_liver_select",
                    "condition_same_tags_as_self": True,
                    "condition_max_level": 5,
                    "message": "タテにする同じ#を持つ自分のLv5以下のライバーを選んでください",
                },
            ],
            "message": "早瀬走のカラーコール成功時効果を発動しますか？",
        }
    ],
    "NJ-BP01-046": [  # 早瀬走
        {
            "trigger": "on_stand",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "このカードをログに置いて1枚引き、登場させる", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {"type": "log_self", "immediate": True},
                {"type": "draw", "amount": 1, "immediate": True},
                {
                    "type": "spawn_from_hand",
                    "target": "my_hand_select",
                    "condition_same_tags_as_self": True,
                    "condition_max_level": 5,
                    "condition_card_type": "LIVER",
                    "message": "【任意】手札から登場させる同じ#を持つLv5以下のライバーを選んでください",
                },
            ],
            "message": "早瀬走のタテになった時効果を発動しますか？",
        }
    ],
    "NJ-BP01-047": [  # 舞元啓介
        {
            "trigger": "on_play",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "手札1枚をログに置いてデッキ上3枚を見る", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {
                    "type": "discard_then",
                    "target": "my_hand_select",
                    "message": "ログに置く手札を1枚選んでください",
                    "then_effects": [
                        {
                            "type": "deck_top_to_hand",
                            "target": "candidate_select",
                            "candidate_source": {
                                "source": "deck_top", "amount": 3,
                                "filter": {"same_tag_as_source": True},
                            },
                            "bottom_rest_on_cancel": True,
                            "message": "【任意】手札に加える同じ#を持つカードを選んでください",
                        }
                    ],
                }
            ],
            "message": "舞元啓介の登場時効果を発動しますか？",
        }
    ],
    "NJ-BP01-048": [  # 舞元啓介（デッキではLv3: card_level で実装）
        {"trigger": "passive", "type": "level_3_in_deck"},
    ],
    "NJ-BP01-049": [  # 社築
        {
            "trigger": "on_play",
            "type": "deck_top_distribute",
            "target": "candidate_select",
            "candidate_source": {"source": "deck_top", "amount": 3, "filter": {}},
            "second_zone": "log",
            "rest_zone": "deck_top",
            "second_message": "ログに置くカードを選んでください（残りはデッキの上へ）",
            "message": "手札に加えるカードを選んでください",
        }
    ],
    "NJ-BP01-050": [  # 社築
        {
            "trigger": "on_play",
            "type": "flip_and_check_own_colors",
            "target": "opp_color_zone_select",
            "require_hidden": True,
            "then_effects": [
                {
                    "type": "deck_top_to_hand",
                    "target": "candidate_select",
                    "candidate_source": {"source": "deck_top", "amount": 2, "filter": {}},
                    "rest_zone": "deck_top",
                    "message": "手札に加えるカードを選んでください（残りはデッキの上へ）",
                }
            ],
            "message": "表にする相手の裏のカラーカードを選んでください",
        }
    ],
    "NJ-BP01-051": [  # レイン・パターソン
        {
            "trigger": "on_play",
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_level_3",
            "then_effects": [
                {"type": "draw", "amount": 1, "immediate": True},
                {"type": "buff_self", "target": "self", "value": 4000},
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        }
    ],
    "NJ-BP01-052": [  # レイン・パターソン
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_same_level",
            "then_effects": [
                {
                    "type": "cannot_block",
                    "target": "opp_liver_select",
                    "message": "ブロッカーを発動できなくする相手のライバーを選んでください",
                }
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        }
    ],
    "NJ-BP01-056": [  # 勝負師の祈り
        {
            "trigger": "on_play",
            "type": "deck_top_spawn",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_top", "amount": 3,
                "filter": {"type": "LIVER", "tag": "#勝負師", "max_level": 3},
            },
            "bottom_rest_on_cancel": True,
            "message": "【任意】登場させるLv3以下の#勝負師 ライバーを選んでください（残りはデッキの下へ）",
        }
    ],
    "NJ-BP01-057": [  # 虹の怪異
        {
            "trigger": "on_play",
            "type": "open_then",
            "target": "opp_color_zone_select",
            "then_effects": [
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_tag": "#オカルト",
                    "condition_card_type": "LIVER",
                    "condition_max_level": 2,
                    "message": "【任意】ログから登場させるLv2以下の#オカルト ライバーを選んでください",
                }
            ],
            "message": "表にする相手のカラーカードを選んでください",
        }
    ],
    "NJ-BP01-058": [  # 早撃ち
        {
            "trigger": "on_play",
            "type": "send_to_log",
            "target": "opp_liver_select",
            "condition_power_max": 6000,
            "message": "ログに置く相手のパワー6000以下のライバーを選んでください",
        },
        {
            "trigger": "on_play",
            "type": "reveal_top_check",
            "immediate": True,
            "amount": 3,
            "check": "all_same_level",
            "then_effects": [
                {
                    "type": "send_to_log",
                    "target": "opp_liver_select",
                    "condition_power_max": 6000,
                    "message": "さらにログに置く相手のパワー6000以下のライバーを選んでください",
                }
            ],
            "message": "デッキの上から3枚を公開し、デッキの下に置きました",
        },
    ],
    "NJ-BP01-060": [  # 熱き勝負師たち
        {
            "trigger": "on_main_phase_start",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "このステージをログに置いて判定する", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {"type": "log_stage_self", "immediate": True},
                {
                    "type": "reveal_top_check",
                    "immediate": True,
                    "amount": 3,
                    "check": "all_same_level",
                    "then_effects": [
                        {
                            "type": "spawn_from_candidate",
                            "target": "candidate_select",
                            "candidate_source": {
                                "source": "hand_or_set",
                                "filter": {"type": "LIVER", "tag": "#勝負師", "level_exact": 5},
                            },
                            "spawn_state": "rest",
                            "message": "【任意】ヨコで登場させるLv5の#勝負師 ライバーを選んでください",
                        }
                    ],
                },
            ],
            "message": "熱き勝負師たちのメインフェイズ開始時効果を発動しますか？",
        }
    ],
    # -------------------------
    # BP01 コメット
    # -------------------------
    "NJ-BP01-061": [  # 皇れお (CHANNEL)
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "discard_then",
            "target": "my_hand_select",
            "message": "ログに置く手札を1枚選んでください",
            "then_effects": [
                {
                    "type": "open_opp_color",
                    "target": "opp_color_zone_select",
                    "message": "表にする相手のカラーカードを選んでください",
                }
            ],
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["RED", "LIGHTBLUE"],
            "type": "spawn_stage_from_log",
            "target": "my_log_select",
            "condition_name": "学園の保健室",
            "condition_card_type": "STAGE",
            "message": "【任意】ログから登場させる「学園の保健室」を選んでください",
        },
    ],
    "NJ-BP01-062": [  # リゼ・ヘルエスタ (CHANNEL)
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "condition_requires_set_zone": True,
            "type": "return_set_then_set",
            "immediate": True,
            "message": "セットエリアのカードを手札に戻しました",
        },
        {
            "trigger": "channel_trigger",
            "trigger_colors": ["LIGHTBLUE", "BLUE"],
            "type": "log_to_set",
            "target": "my_log_select",
            "condition_name": "リゼ・ヘルエスタ",
            "condition_card_type": "LIVER",
            "condition_levels": [4, 5],
            "message": "【任意】セットエリアに置くLv4かLv5の「リゼ・ヘルエスタ」を選んでください",
        },
    ],
    "NJ-BP01-063": [  # 卯月コウ
        {
            "trigger": "on_stand",
            "type": "deck_top_to_set",
            "target": "candidate_select",
            "candidate_source": {"source": "deck_top", "amount": 3, "filter": {}},
            "bottom_rest_on_cancel": True,
            "message": "【任意】セットエリアに置くカードを選んでください",
        }
    ],
    "NJ-BP01-065": [  # 卯月コウ
        {
            "trigger": "on_my_turn_end",
            "condition_state": "rest",
            "type": "stand_target",
            "target": "my_liver_select",
            "condition_name": "魔界ノりりむ",
            "condition_max_level": 1,
            "message": "タテにする自分のLv1以下の「魔界ノりりむ」を選んでください",
        }
    ],
    "NJ-BP01-066": [  # 笹木咲
        {"trigger": "on_stand", "type": "draw", "amount": 1,
         "message": "カードを1枚引きました"},
    ],
    "NJ-BP01-067": [  # 篠宮ゆの
        {
            "trigger": "on_destroyed_in_battle_in_opp_turn",
            "condition_my_log_tag_count": {"tag": "#学園", "count": 4},
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "message": "表にする相手のカラーカードを選んでください",
        }
    ],
    "NJ-BP01-068": [  # 篠宮ゆの
        {
            "trigger": "on_my_liver_color_call_success",
            "condition_per_turn": 1,
            "type": "stand_target",
            "target": "my_liver_select",
            "condition_tag": "#学園",
            "exclude_name": "篠宮ゆの",
            "message": "タテにする「篠宮ゆの」以外の自分の#学園 ライバーを選んでください",
        }
    ],
    "NJ-BP01-072": [  # 城瀬いすみ
        {
            "trigger": "on_my_liver_color_call_success",
            "condition_per_turn": 1,
            "type": "open_opp_color",
            "target": "opp_color_zone_select",
            "select_count": 2,
            "message": "表にする相手のカラーカードを2枚選んでください",
        }
    ],
    "NJ-BP01-073": [  # 皇れお
        {
            "trigger": "on_play",
            "type": "deck_search_to_hand",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_search",
                "filter": {"type": "STAGE", "name": "学園の保健室"},
            },
            "message": "【任意】手札に加える「学園の保健室」を選んでください",
        }
    ],
    "NJ-BP01-074": [  # 皇れお
        {
            "trigger": "on_play",
            "condition_my_log_has_names": ["篠宮ゆの", "城瀬いすみ", "花籠つばさ"],
            "type": "gain_all_colors_this_turn",
            "target": "self",
            "message": "すべての色を得ました",
        }
    ],
    "NJ-BP01-075": [  # 皇れお
        {
            "trigger": "on_my_liver_color_call_success",
            "condition_per_turn": 1,
            "type": "spawn_from_log",
            "target": "my_log_select",
            "condition_tag": "#学園",
            "condition_card_type": "LIVER",
            "condition_level_exact": 0,
            "message": "【任意】ログから登場させるLv0の#学園 ライバーを選んでください",
        }
    ],
    "NJ-BP01-076": [  # 花籠つばさ
        {
            "trigger": "on_other_attacked",
            "type": "sacrifice_self_to_cancel_attack",
            "condition_state": "rest",
            "exclude_attacked_name": "花籠つばさ",
        }
    ],
    "NJ-BP01-078": [  # 花籠つばさ
        {
            "trigger": "on_my_liver_color_call_success",
            "condition_per_turn": 1,
            "type": "cast_event_from_log_then_bottom",
            "target": "my_log_select",
            "condition_name": "学園の校章",
            "condition_card_type": "EVENT",
            "message": "【任意】ログから発動する「学園の校章」を選んでください",
        }
    ],
    "NJ-BP01-079": [  # 魔界ノりりむ
        {
            "trigger": "on_play",
            "type": "deck_top_to_hand",
            "target": "candidate_select",
            "candidate_source": {
                "source": "deck_top", "amount": 3,
                "filter": {"event_or_name": "卯月コウ"},
            },
            "bottom_rest_on_cancel": True,
            "message": "【任意】手札に加えるイベントか「卯月コウ」のライバーを選んでください",
        }
    ],
    "NJ-BP01-080": [  # 魔界ノりりむ
        {"trigger": "on_attacked", "type": "blocker"},
    ],
    "NJ-BP01-081": [  # 魔界ノりりむ
        {
            "trigger": "on_my_turn_end",
            "condition_state": "rest",
            "type": "stand_target",
            "target": "my_liver_select",
            "condition_name": "卯月コウ",
            "condition_max_level": 1,
            "message": "タテにする自分のLv1以下の「卯月コウ」を選んでください",
        }
    ],
    "NJ-BP01-083": [  # リゼ・ヘルエスタ
        {
            "trigger": "on_my_turn_end",
            "condition_state": "rest",
            "type": "deck_top_to_set",
            "target": "candidate_select",
            "candidate_source": {"source": "deck_top", "amount": 3, "filter": {}},
            "bottom_rest_on_cancel": True,
            "message": "【任意】セットエリアに置くカードを選んでください",
        }
    ],
    "NJ-BP01-085": [  # リゼ・ヘルエスタ（防御応答で実装）
        {"trigger": "passive", "type": "flip_own_color_to_cancel_color_call_once"},
    ],
    "NJ-BP01-086": [  # 一休み
        {
            "trigger": "on_play",
            "condition_field_names_any": ["卯月コウ", "魔界ノりりむ"],
            "type": "deck_top_to_set",
            "target": "candidate_select",
            "candidate_source": {"source": "deck_top", "amount": 3, "filter": {}},
            "bottom_rest_on_cancel": True,
            "message": "【任意】セットエリアに置くカードを選んでください",
        }
    ],
    "NJ-BP01-087": [  # 学園の校章
        {
            "trigger": "on_play",
            "type": "gain_all_colors",
            "target": "my_liver_select",
            "condition_tag": "#学園",
            "message": "すべての色を得る自分の#学園 ライバーを選んでください",
        }
    ],
    "NJ-BP01-088": [  # 皇女の威光
        {
            "trigger": "on_play",
            "type": "spawn_from_candidate",
            "target": "candidate_select",
            "candidate_source": {
                "source": "set_zone",
                "filter": {"type": "LIVER", "tag": "#カーニバル", "max_level": 5},
            },
            "message": "【任意】セットエリアから登場させるLv5以下の#カーニバル ライバーを選んでください",
        },
        {
            "trigger": "on_play",
            "type": "opp_flip_controller_color",
            "immediate": True,
            "message": "相手に自分のカラーカードを表にさせます",
        },
    ],
    "NJ-BP01-089": [  # 学園の保健室
        {
            "trigger": "on_my_liver_destroyed_in_opp_turn",
            "condition_destroyed_tag": "#学園",
            "type": "confirm_then",
            "target": "candidate_select",
            "candidate_source": {
                "source": "confirm",
                "options": [
                    {"label": "このステージをログに置いてライバーをヨコで登場させる", "value": "yes"},
                    {"label": "発動しない", "value": "no"},
                ],
            },
            "then_effects": [
                {"type": "log_stage_self", "immediate": True},
                {"type": "respawn_destroyed_liver", "immediate": True},
            ],
            "message": "学園の保健室の効果を発動しますか？",
        }
    ],
    "NJ-BP01-090": [  # Rainy Day
        {
            "trigger": "on_activate_main",
            "condition_per_turn": 1,
            "type": "absorb_deck_top",
            "amount": 1,
            "under_threshold": 3,
            "threshold_effects": [
                {"type": "send_stage_and_under_to_deck_bottom", "immediate": True},
                {
                    "type": "spawn_from_log",
                    "target": "my_log_select",
                    "condition_name": "リゼ・ヘルエスタ",
                    "condition_card_type": "LIVER",
                    "condition_max_level": 4,
                    "message": "ログから登場させるLv4以下の「リゼ・ヘルエスタ」を選んでください",
                },
            ],
            "message": "デッキからカードを下に置きました",
        }
    ],
    # -------------------------
    # BP01 ステラ（121/122は複合クラスチャンネル）
    # -------------------------
    'NJ-BP01-091': [{'trigger': 'channel_trigger', 'trigger_colors': ['PURPLE'], 'type': 'spawn_from_log', 'target': 'my_log_select', 'condition_tag': '#特異性', 'condition_card_type': 'LIVER', 'condition_max_level': 2, 'spawn_state': 'rest', 'message': '【任意】ログからヨコで登場させるLv2以下の#特異性 ライバーを選んでください'}],
    'NJ-BP01-092': [{'trigger': 'on_activate_main', 'condition_per_turn': 1, 'type': 'return_to_deck_bottom_then_check', 'target': 'my_liver_select', 'condition_name': '夜見れな', 'message': 'デッキの下に置く自分の「夜見れな」を選んでください'}, {'trigger': 'channel_trigger', 'trigger_colors': ['YELLOW', 'PURPLE'], 'type': 'cannot_color_call', 'target': 'opp_liver_select', 'message': 'カラーコールできなくする相手のライバーを選んでください'}],
    'NJ-BP01-093': [{'trigger': 'on_attacked', 'type': 'blocker'}],
    'NJ-BP01-095': [{'trigger': 'on_destroyed_in_battle_in_opp_turn', 'type': 'confirm_then', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '勝利した相手ライバーを手札に戻す', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'then_effects': [{'type': 'return_winner_to_hand', 'immediate': True}], 'message': 'アルス・アルマルの効果を発動しますか？'}],
    'NJ-BP01-097': [{'trigger': 'on_color_call_success', 'type': 'return_self_then_deck_top_spawn', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': 'このカードを手札に戻してデッキ上から登場させる', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'message': 'カラーコール成功時効果を発動しますか？'}],
    'NJ-BP01-103': [{'trigger': 'on_color_call_success', 'type': 'return_self_then_deck_top_spawn', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': 'このカードを手札に戻してデッキ上から登場させる', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'message': 'カラーコール成功時効果を発動しますか？'}],
    'NJ-BP01-107': [{'trigger': 'on_color_call_success', 'type': 'return_self_then_deck_top_spawn', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': 'このカードを手札に戻してデッキ上から登場させる', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'message': 'カラーコール成功時効果を発動しますか？'}],
    'NJ-BP01-099': [{'trigger': 'on_play', 'type': 'flip_and_check_own_colors', 'target': 'opp_color_zone_select', 'require_hidden': True, 'then_effects': [{'type': 'buff_self', 'target': 'self', 'value': 3000}], 'message': '表にする相手の裏のカラーカードを選んでください'}],
    'NJ-BP01-100': [{'trigger': 'passive', 'type': 'own_turn_other_livers_plus_1000'}],
    'NJ-BP01-101': [{'trigger': 'passive', 'type': 'plus_2000_if_other_lv3_plus_tokusei'}],
    'NJ-BP01-102': [{'trigger': 'on_play', 'type': 'confirm_then', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '他の#特異性 をログに置いて相手を手札に戻す', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'then_effects': [{'type': 'sacrifice_other_then', 'target': 'my_liver_select', 'exclude_self': True, 'condition_tag': '#特異性', 'message': 'ログに置くこのカード以外の自分の#特異性 ライバーを選んでください', 'then_effects': [{'type': 'return_to_hand', 'target': 'opp_liver_select', 'condition_max_level': 1, 'message': '手札に戻す相手のLv1以下のライバーを選んでください'}]}], 'message': '倉持めるとの登場時効果を発動しますか？'}],
    'NJ-BP01-104': [{'trigger': 'on_play', 'type': 'confirm_then', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '手札1枚をログに置いてタテにし+2000', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'then_effects': [{'type': 'discard_then', 'target': 'my_hand_select', 'message': 'ログに置く手札を1枚選んでください', 'then_effects': [{'type': 'stand_self_and_buff', 'target': 'self', 'value': 2000}]}], 'message': '倉持めるとの登場時効果を発動しますか？'}],
    'NJ-BP01-105': [{'trigger': 'on_play', 'type': 'draw', 'amount': 1, 'immediate': True, 'message': 'カードを1枚引きました'}, {'trigger': 'on_play', 'type': 'hand_to_deck_top', 'target': 'my_hand_select', 'message': 'デッキの上に置く手札を1枚選んでください'}],
    'NJ-BP01-106': [{'trigger': 'passive', 'type': 'opp_turn_rest_plus_1000_to_other_tokusei'}],
    'NJ-BP01-108': [{'trigger': 'passive', 'type': 'replacement_discard_tokusei_hand_once_per_turn'}],
    'NJ-BP01-109': [{'trigger': 'on_play', 'type': 'destroy_all_opp_livers', 'immediate': True, 'message': '相手のライバーすべてをログに置きました'}, {'trigger': 'on_play', 'type': 'buff_self', 'target': 'self', 'value': 3000000000000, 'immune_opp_log': True, 'message': 'パワー+3000000000000し、相手の効果でログに置かれなくなりました'}],
    'NJ-BP01-110': [{'trigger': 'on_play', 'type': 'deck_top_reorder_choice', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': 'デッキの上に置く', 'value': 'top'}, {'label': 'デッキの下に置く', 'value': 'bottom'}]}, 'amount': 5, 'message': 'デッキの上5枚を上と下のどちらに置きますか？（並び順はそのまま）'}],
    'NJ-BP01-112': [{'trigger': 'on_play', 'type': 'deck_top_distribute', 'target': 'candidate_select', 'candidate_source': {'source': 'deck_top', 'amount': 3, 'filter': {}}, 'second_zone': 'deck_top', 'rest_zone': 'deck_bottom', 'second_message': 'デッキの上に置くカードを選んでください（残りはデッキの下へ）', 'message': '手札に加えるカードを選んでください'}],
    'NJ-BP01-113': [{'trigger': 'on_logged_by_own_effect', 'type': 'return_to_hand', 'target': 'opp_liver_select', 'condition_max_level': 1, 'message': '【任意】手札に戻す相手のLv1以下のライバーを選んでください'}],
    'NJ-BP01-114': [{'trigger': 'on_play', 'condition_opp_all_color_open': True, 'type': 'return_to_hand', 'target': 'opp_liver_select', 'condition_max_level': 1, 'message': '手札に戻す相手のLv1以下のライバーを選んでください'}],
    'NJ-BP01-115': [{'trigger': 'on_play', 'type': 'deck_top_to_log_check', 'immediate': True, 'spawn_filter': {'type': 'LIVER', 'same_tag_as_source': True, 'max_level': 2}, 'message': 'デッキの上から1枚をログに置きました'}],
    'NJ-BP01-117': [{'trigger': 'on_play', 'type': 'draw', 'amount': 3, 'immediate': True, 'message': 'カードを3枚引きました'}, {'trigger': 'on_play', 'type': 'choose_hand_to_deck_zone', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '手札3枚をデッキの上に置く', 'value': 'top'}, {'label': '手札3枚をデッキの下に置く', 'value': 'bottom'}]}, 'select_count': 3, 'message': '手札3枚をデッキの上と下のどちらに置きますか？'}],
    'NJ-BP01-118': [{'trigger': 'on_play', 'type': 'confirm_then', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '手札のLv3以下のカードをログに置く', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'then_effects': [{'type': 'discard_then', 'target': 'my_hand_select', 'condition_max_level': 3, 'message': 'ログに置く手札のLv3以下のカードを選んでください', 'then_effects': [{'type': 'return_all_opp_same_level_as_discarded', 'immediate': True}]}], 'message': '大敗の効果を発動しますか？'}],
    'NJ-BP01-119': [{'trigger': 'on_activate_main', 'condition_per_turn': 1, 'type': 'deck_top_to_hand', 'target': 'candidate_select', 'candidate_source': {'source': 'deck_top', 'amount': 3, 'filter': {'tag': '#特異性'}}, 'rest_zone': 'deck_top', 'message': '【任意】手札に加える#特異性 のカードを選んでください（残りはデッキの上へ）'}, {'trigger': 'on_activate_main', 'condition_per_turn': 1, 'type': 'hand_to_deck_top', 'target': 'my_hand_select', 'message': 'デッキの上に置く手札を1枚選んでください'}],
    'NJ-BP01-120': [{'trigger': 'on_activate_main', 'condition_per_turn': 1, 'type': 'draw', 'amount': 1, 'immediate': True, 'message': 'カードを1枚引きました'}, {'trigger': 'on_activate_main', 'condition_per_turn': 1, 'type': 'hand_to_deck_top', 'target': 'my_hand_select', 'message': 'デッキの上に置く手札を1枚選んでください'}],
    'NJ-BP01-121': [{'trigger': 'on_my_turn_end', 'type': 'confirm_then', 'target': 'candidate_select', 'candidate_source': {'source': 'confirm', 'options': [{'label': '#Brown ライバーをログに置いて手札から登場させる', 'value': 'yes'}, {'label': '発動しない', 'value': 'no'}]}, 'then_effects': [{'type': 'log_own_then_spawn_from_hand', 'target': 'my_liver_select', 'condition_tag': '#Brown', 'message': 'ログに置く自分の#Brown ライバーを選んでください'}], 'message': 'おせき班のターン終了時効果を発動しますか？'}, {'trigger': 'channel_trigger', 'trigger_colors': ['ORANGE'], 'type': 'cannot_attack_or_color_call', 'target': 'opp_liver_select', 'condition_lacks_color': 'ORANGE', 'message': '攻撃とカラーコールできなくする、橙を持たない相手のライバーを選んでください'}],
    'NJ-BP01-122': [{'trigger': 'on_my_liver_played', 'condition_per_turn': 1, 'condition_min_level': 5, 'condition_tag': '#ゲーマー', 'type': 'deck_top_to_log_check', 'immediate': True, 'to_hand_filter': {'type': 'LIVER', 'names': ['笹木咲', '椎名唯華']}, 'to_hand_optional': True, 'message': 'デッキの上から1枚をログに置きました'}, {'trigger': 'channel_trigger', 'trigger_colors': ['RED'], 'type': 'deck_top_to_log_check', 'immediate': True, 'shuffle': True, 'cast_event_tag': '#ゲーマー', 'message': 'デッキをシャッフルし、上から1枚をログに置きました'}],
}
