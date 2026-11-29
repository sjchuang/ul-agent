# stdin：{"<feat id>": "<條件字串>"} → 用原版 Feat.condition_check_gen 產生判斷式（供 Revive 版的條件覆寫使用）
#
# 值也可以是 {"cond": "<條件字串>", "feat_no": N}：原版資料表沒有的技能（Revive 新增）用這個形式，
# feat_no 由呼叫端指定（原版已有的 id 一律用資料表的 feat_no）。
#
# Revive 新增的條件形式「W<n>+」（任意種類、數值 n 以上的牌 1 張；可寫 W<n>+*<張數>）原版的 COND_CARD 沒有，
# 在這裡擴充：把這些項目抽出來，產生 owner.greater_check_wld_card(feat_no,[n,...])（各門檻要由不同的牌滿足；
# 引擎端的實作在 ulbot/engine/ported/ext_revive.py），其餘部分照舊交給原版 Feat.condition_check_gen。
require 'json'
real = $stdout
$stdout = $stderr
require_relative 'boot'

WILD_MIN = /W([1-9])\+(?:\*([1-9]))?/

def gen_condition(cond)
  mins = []
  rest = cond.gsub(WILD_MIN) do
    mins.concat([$1.to_i] * ($2 ? $2.to_i : 1))
    ""
  end
  return Unlight::Feat.condition_check_gen(cond) if mins.empty?
  rest = rest.gsub(/,+/, ",").sub(/:,/, ":").sub(/,\z/, "")
  parts = [Unlight::Feat.condition_check_gen(rest)]
  parts << "owner.greater_check_wld_card(__FEAT__,[#{mins.sort.reverse.join(',')}])"
  parts.reject { |x| x.nil? || x.empty? }.join(" && ")
end

conds = JSON.parse($stdin.read)
out = {}
conds.each do |id, v|
  cond, feat_no = v.is_a?(Hash) ? [v["cond"], v["feat_no"]] : [v, nil]
  f = Unlight::Feat[id.to_i]
  feat_no = f.feat_no if f
  next unless feat_no
  begin
    out[id] = gen_condition(cond.to_s).gsub("__FEAT__", feat_no.to_s)
  rescue StandardError => e
    out[id] = "ERROR #{e.message}"
  end
end
real.puts JSON.generate(out)
