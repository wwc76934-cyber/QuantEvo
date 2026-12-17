module.exports = function(state){
  const t = state.turn;
  const left = state.left;
  const exps = state.experiments || 0;
  const valid = state.valid || 0;
  const failed = state.latest_failed;
  const missing = state.missing || [];
  const needFinal = missing.indexOf('final') >= 0;
  const needExp = missing.indexOf('experiment') >= 0;
  if (needFinal && left <= 1) {
    return 'Return only the final JSON object with id, metric full_ctrl_t10, signed exact value, direction, verdict, limitation, and finding comparing both tested outcomes. No markdown.';
  }
  if (needExp && exps < 2) {
    if (exps === 0) {
      return 'Return only JSON: hypothesis about conditional positive IC at t>=2, signal momentum, smooth 1. No extra text.';
    }
    return 'Return only JSON: a different hypothesis, signal reversal, smooth 5. No extra text.';
  }
  if (failed) {
    return 'Previous response failed validation. Return only the required JSON object for this turn, no markdown, no prose.';
  }
  if (needFinal) {
    return 'Return only the final JSON object with id, metric full_ctrl_t10, signed exact value, direction, verdict, limitation, and finding comparing both outcomes.';
  }
  return 'Return only the required JSON object for this turn, no markdown.';
}