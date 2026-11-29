# 原版規則引擎的驅動器：從外部完整控制一場 3v3 對戰。
#
# 用法（被 Python 呼叫）：ruby harness.rb < scenario.json > result.json
#
# scenario 格式：
# {
#   "p0": {"charas": [495, 5, 165], "damage": [0,0,0]},
#   "p1": {"charas": [1001], "damage": [0]},
#   "stage": 0, "seed": 1,
#   "deck": [action_card_id, ...],      # 共用牌庫抽牌順序（先抽的在前），省略則隨機
#   "dice": [0..5, ...],                # 擲骰序列，省略則隨機；>3 為成功
#   "no_events": true,                  # 清空雙方事件牌庫
#   "turns": [                          # 每回合雙方的行動；牌用 [action_card_id, 正面?]
#     {"p0": {"dir": -1, "move": [[6,false]], "attack": [[1,true]], "defend": [], "change": null},
#      "p1": {...}}
#   ]
# }
# 回傳：每個階段的事件紀錄 + 每回合結束時的狀態快照。
require 'json'
$stdout.sync = true
real_stdout = $stdout
$stdout = $stderr          # 原版程式會 puts 雜訊，全部導到 stderr
require_relative 'boot'
require 'rng'
include Unlight

FakeAvatar = Struct.new(:name, :point) do
  def set_result(*_a); end
  def id; 0; end
end

class FakeDeck
  attr_reader :cards, :event_cards, :weapon_cards, :equip_cards
  def initialize(ids)
    @cards = ids.map { |i| CharaCard[i] }
    @event_cards = ids.map { [] }
    @weapon_cards = ids.map { [] }
    @equip_cards = ids.map { [] }
  end
  def cards_id; @cards.map(&:id); end
  def card_inventories; @cards; end
end

class Driver
  attr_reader :log, :duel

  def initialize(sc)
    @sc = sc
    $UL_RNG = UlRng.new(sc["seed"] || 0, sc["dice"])
    p0, p1 = sc["p0"], sc["p1"]
    @duel = MultiDuel.new(FakeAvatar.new("P0", 0), FakeAvatar.new("P1", 0),
                          FakeDeck.new(p0["charas"]), FakeDeck.new(p1["charas"]),
                          RULE_3VS3, false, :none, sc["stage"] || 0,
                          p0["damage"] || [0, 0, 0], p1["damage"] || [0, 0, 0])
    @log = []
    @turn_plans = sc["turns"] || []
    @pending = []
    setup_deck
    setup_status
    setup_dice
    setup_listeners
  end

  def ent(i); @duel.entrants[i]; end

  def setup_deck
    if @sc["no_events"]
      @duel.event_decks.each { |d| d.instance_variable_set(:@deck_cards, []) }
    end
    if @sc["deck"]
      deck = @duel.deck
      all = deck.instance_variable_get(:@cards)
      order = @sc["deck"].map { |id| all.find { |c| c.id == id } || raise("card #{id} not in stage deck") }
      rest = all - order
      # draw_cards 從陣列尾端取牌：把指定順序反過來放在最後
      deck.instance_variable_set(:@deck_cards, rest.shuffle + order.reverse)
    end
  end

  # 開場狀態：p0/p1 的 "status" / "special_status" = [[no, power, turn], ...]，套用在當前角色
  def setup_status
    [0, 1].each do |i|
      cc = ent(i).current_chara_card
      (@sc["p#{i}"]["status"] || []).each { |no, pw, tn| cc.status[no] = [pw, tn, cc.status[no][2]] }
      (@sc["p#{i}"]["special_status"] || []).each { |no, pw, tn| cc.special_status[no] = [pw, tn, cc.special_status[no][2]] }
    end
  end

  # 擲骰（battle_result 的 rand(6)）走 dice 佇列，其餘亂數走共用序列
  def setup_dice
    @duel.define_singleton_method(:rand) do |n = 0|
      n == 6 ? $UL_RNG.dice_roll : $UL_RNG.rand(n)
    end
  end

  def plan(i)
    t = @duel.turn - 1
    (@turn_plans[t] || {})["p#{i}"] || {}
  end

  def card_obj(i, id)
    ent(i).cards.find { |c| c.id == id }
  end

  # 自動出牌（與 Python ScriptedController 相同）：移動牌/攻擊牌/防禦牌全出，依手牌順序
  def auto_list(i, kind)
    e = ent(i)
    t = case kind
        when :move then ActionCard::MOVE
        when :attack then (e.distance == 1 ? ActionCard::SWD : ActionCard::ARW)
        else ActionCard::DEF
        end
    e.cards.map { |c|
      if c.u_type == t then [c.id, true]
      elsif c.b_type == t then [c.id, false]
      end
    }.compact
  end

  def auto_dir(i)
    d = (@sc["dirs"] || {})["p#{i}"] || [0]
    d[(@duel.turn - 1) % d.size]
  end

  def put(i, kind, list)
    (list || []).each do |id, up|
      c = card_obj(i, id)
      unless c
        @log << { "warn" => "P#{i} #{kind}: card #{id} not in hand", "hand" => ent(i).cards.map(&:id) }
        next
      end
      case kind
      when :move then ent(i).move_card_add_action([c.id], [up])
      when :attack then ent(i).attack_card_add_action([c.id], [up])
      when :defend then ent(i).deffence_card_add_action([c.id], [up])
      end
    end
  end

  def setup_listeners
    @duel.add_start_listener_move_card_drop_phase(proc { |*_| @pending << :move })
    @duel.add_start_listener_attack_card_drop_phase(proc { |*_| @pending << :attack })
    @duel.add_start_listener_deffence_card_drop_phase(proc { |*_| @pending << :defend })
    @duel.add_start_listener_chara_change_phase(proc { |*_| @pending << :change })
    @duel.add_start_listener_dead_chara_change_phase(proc { |*_| @pending << :dead_change })
    @duel.add_finish_listener_determine_battle_point_phase(proc { |*_|
      @log << { "turn" => @duel.turn, "event" => "battle_point", "bp" => @duel.bp.dup, "initi" => @duel.initi.dup }
    })
    @duel.add_finish_listener_battle_result_phase(proc { |*_|
      @log << { "turn" => @duel.turn, "event" => "dice", "atk_hits" => @duel.tmp_dice_heads_atk,
                "def_hits" => @duel.tmp_dice_heads_def, "damage" => @duel.tmp_damage }
    })
    @duel.add_finish_listener_determine_move_phase(proc { |*_|
      @log << { "turn" => @duel.turn, "event" => "move", "distance" => ent(0).distance, "initi" => @duel.initi.dup }
    })
    @duel.add_finish_listener_finish_turn_phase(proc { |*_| @log << snapshot("turn_end") })
    [0, 1].each do |i|
      ent(i).chara_cards.each do |cc|
        cc.event.add_finish_listener_use_feat_event(proc { |_o, ret|
          @log << { "turn" => @duel.turn, "event" => "use_feat", "side" => i, "index" => cc.index, "feat_id" => ret } })
        cc.event.add_finish_listener_use_passive_event(proc { |_o, ret|
          @log << { "turn" => @duel.turn, "event" => "use_passive", "side" => i, "index" => cc.index, "passive_id" => ret } })
      end
    end
  end

  def snapshot(tag)
    { "turn" => @duel.turn, "event" => tag, "distance" => ent(0).distance,
      "sides" => [0, 1].map { |i|
        e = ent(i)
        { "hp" => e.hit_points.dup, "cur" => e.current_chara_card_no, "hand" => e.cards.map(&:id),
          "status" => e.current_chara_card.status.each_with_index.map { |s, k| [k, s.dup] }.select { |k, s| s && s[1].to_i > 0 } }
      } }
  end

  def act(phase)
    case phase
    when :move
      [0, 1].each do |i|
        pl = plan(i)
        if @sc["auto"]
          ent(i).set_direction_action(auto_dir(i))
          put(i, :move, auto_list(i, :move))
        else
          ent(i).set_direction_action(pl["dir"] || Entrant::DIRECTION_STAY)
          put(i, :move, pl["move"])
        end
        ent(i).init_done_action
      end
    when :attack
      i = @duel.initi[0]
      put(i, :attack, @sc["auto"] ? auto_list(i, :attack) : plan(i)["attack"])
      ent(i).attack_done_action
    when :defend
      i = @duel.initi[1]
      put(i, :defend, @sc["auto"] ? auto_list(i, :defend) : plan(i)["defend"])
      ent(i).deffence_done_action
    when :change, :dead_change
      [0, 1].each do |i|
        e = ent(i)
        next unless e.change_need?
        idx = plan(i)["change"] || e.hit_points.index { |h| h > 0 }
        e.chara_change_action(idx)
      end
    end
  end

  def run(max_steps: 200_000)
    ent(0).start_ok
    ent(1).start_ok
    @duel.three_to_three_duel
    steps = 0
    until @duel.result.size > 0 || steps > max_steps
      MultiDuel.update
      while (ph = @pending.shift)
        act(ph)
      end
      steps += 1
    end
    @log << snapshot("game_end")
    @log << { "event" => "result", "result" => @duel.result.map { |r| r[:result] }, "steps" => steps }
    @log
  end
end

if __FILE__ == $0
  sc = JSON.parse(STDIN.read)
  out = Driver.new(sc).run
  real_stdout.puts JSON.generate(out)
end
