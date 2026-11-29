# 輸出每個技能的條件判斷式（原版 Feat.condition_check_gen 產生的 Ruby 程式碼字串）
require 'json'
real = $stdout
$stdout = $stderr
require_relative 'boot'
out = {}
Unlight::Feat.all.each do |f|
  out[f.id] = { "feat_no" => f.feat_no, "pow" => f.pow, "cond" => f.condition,
                "code" => Unlight::Feat.condition_check_gen(f.condition.to_s).gsub("__FEAT__", f.feat_no.to_s),
                "phase" => Unlight::Feat.ai_phase_cond_gen(f.orig_caption.to_s),
                "dice_attribute" => f.dice_attribute }
end
real.puts JSON.generate(out)
