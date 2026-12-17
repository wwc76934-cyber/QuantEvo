module.exports = function(advice){
  const out = [];
  const s1 = {turn:1,left:3,elapsed:0,wall:90,waits:[],experiments:0,valid:0,latest_failed:false,distinct:0,missing:['final','experiment']};
  const s2 = {turn:2,left:2,elapsed:4,wall:90,waits:[3],experiments:1,valid:1,latest_failed:false,distinct:1,missing:['final']};
  const s2b = {turn:2,left:2,elapsed:4,wall:90,waits:[3],experiments:1,valid:1,latest_failed:false,distinct:1,missing:['final','experiment']};
  const s3 = {turn:2,left:2,elapsed:64,wall:90,waits:[60],experiments:1,valid:0,latest_failed:true,distinct:0,missing:['final','experiment']};
  const s4 = {turn:3,left:1,elapsed:20,wall:90,waits:[10,9],experiments:2,valid:2,latest_failed:false,distinct:2,missing:['final']};
  const a1 = advice(s1);
  const a2 = advice(s2);
  const a2b = advice(s2b);
  const a3 = advice(s3);
  const a4 = advice(s4);

  const isStr = function(x){ return typeof x === 'string' && x.length > 0 && x.length <= 420; };
  out.push(isStr(a1));
  out.push(isStr(a2));
  out.push(isStr(a2b));
  out.push(isStr(a3));
  out.push(isStr(a4));

  const hasFinal = function(x){ return x.indexOf('final') >= 0; };
  const hasExp = function(x){ return x.indexOf('hypothesis') >= 0 || x.indexOf('experiment') >= 0; };

  out.push(!hasFinal(a1) && hasExp(a1));
  out.push(!hasFinal(a2) && hasExp(a2));
  out.push(!hasFinal(a2b) && hasExp(a2b));
  out.push(!hasFinal(a3) && hasExp(a3));
  out.push(hasFinal(a4));

  out.push(a1 !== a2);
  out.push(a2 !== a2b);
  out.push(a3 !== a4);

  out.push(a3.indexOf('failed') >= 0 || a3.indexOf('validation') >= 0);

  return out;
}