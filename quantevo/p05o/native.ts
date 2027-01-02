// Only the loopback controller has access to storage or computation.
export default function(pi: any) {
  const text = {type: "string"}
  function tool(name: string, description: string, properties: any, required: string[]) {
    pi.registerTool({
      name, label: name, description,
      parameters: {type:"object", properties, required, additionalProperties:false},
      async execute(id: string, args: any) {
        const response = await fetch("http://127.0.0.1:8199/research", {
          method:"POST", headers:{"Content-Type":"application/json"},
          body:JSON.stringify({action:name,args})
        })
        return {content:[{type:"text",text:await response.text()}],details:{}}
      }
    })
  }
  tool("define_pair","Validate or replace a draft. Signed formulas, economic hypothesis and discriminating rival. Returns derived dependencies.",{
    main:text, challenge:text, hypothesis:text, rival:text,
    min_names:{type:"integer",minimum:30,maximum:60},
    history:{type:"string",enum:["current","continuous"]}
  },["main","challenge","hypothesis","rival"])
  tool("measure_pair","Synthetic preview. On success seal both and measure both on the common sample.",{},[])
  tool("portfolio","Test only the registered primary. Explain ex ante choice and bias.",{reason:text},["reason"])
  tool("interpret","Write all nine Chinese paragraphs or update specific sections after review. Each is plain prose.",Object.fromEntries(
    "mechanism method support against alternative stability implementation limits next".split(" ").map(k=>[k,text])),[])
}
