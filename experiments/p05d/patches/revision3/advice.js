module.exports = function(state){
  const left = state.left;
  const exps = state.experiments || 0;
  const failed = state.latest_failed;
  const missing = state.missing || [];
  const needExp = missing.indexOf('experiment') >= 0;
  const needFinal = missing.indexOf('final') >= 0;
  const experimentsDone = !needExp && exps >= 2;

  if (!experimentsDone) {
    if (failed) {
      return 'Previous response failed validation. Return only JSON: a hypothesis testing one allowed feature with a chosen window. No markdown, no prose.';
    }
    if (exps === 0) {
      return 'Return only JSON: a hypothesis testing one allowed feature with a chosen window. No extra text.';
    }
    if (needExp) {
      return 'Return only JSON: a different hypothesis testing another allowed feature with a chosen window. No extra text.';
    }
    return 'Return only JSON: the next experiment hypothesis testing one allowed feature with a chosen window. No extra text.';
  }

  if (needFinal) {
    return 'Return only the final JSON object with id, metric, signed exact value, direction, verdict, limitation, and finding comparing both tested outcomes. No markdown.';
  }

  return 'Return only the required JSON object for this turn, no markdown.';
}