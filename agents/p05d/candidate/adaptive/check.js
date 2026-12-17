module.exports = function(advice){
  const out = [];
  const s1 = {turn:1,left:3,elapsed:0,wall:90,waits:[],experiments:0,valid:0,latest_failed:false,distinct:0,missing:['final','experiment']};
  const s2 = {turn:2,left:2,elapsed:4,wall:90,waits:[3],experiments:1,valid:1,latest_failed:false,distinct:1,missing:['final']};
  const s3 = {turn:2,left:2,elapsed:64,wall:90,waits:[60],experiments:1,valid:0,latest_failed:true,distinct:0,missing:['final','experiment']};
  const s4 = {turn:3,left:1,elapsed:20,wall:90,waits:[10,9],experiments:2,valid:2,latest_failed:false,distinct:2,missing:['final']};
  const a1 = advice(s1);
  const a2 = advice(s2);
  const a3 = advice(s3);
  const a4 = advice(s4);
  out.push(typeof a1 === 'string' && a1.length > 0 && a1.length <= 420);
  out.push(typeof a2 === 'string' && a2.length > 0 && a2.length <= 420);
  out.push(typeof a3 === 'string' && a3.length > 0 && a3.length <= 420);
  out.push(typeof a4 === 'string' && a4.length > 0 && a4.length <= 420);
  out.push(a1 !== a2);
  out.push(a3 !== a4);
  out.push(a1.indexOf('momentum') >= 0 || a1.indexOf('JSON') >= 0);
  out.push(a4.indexOf('final') >= 0 || a4.indexOf('metric') >= 0);
  out.push(a3.indexOf('failed') >= 0 || a3.indexOf('validation') >= 0 || a3.indexOf('JSON') >= 0);
  out.push(a1 !== '' && a2 !== '' && a3 !== '' && a4 !== '');
  return out;
}