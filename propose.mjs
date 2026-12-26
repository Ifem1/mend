import fs from 'node:fs';
import {getLlama,LlamaChatSession} from 'node-llama-cpp';
const evidence=JSON.parse(fs.readFileSync(process.argv[2]));
const llama=await getLlama({gpu:false,build:'never'});
const model=await llama.loadModel({modelPath:process.env.MEND_MODEL || "Qwen3-4B-Instruct-2507-Q4_K_M.gguf",gpuLayers:0});
const ctx=await model.createContext({contextSize:4096,threads:8});
const config={type:'object',properties:{quantity:{enum:['units','cartons']},target:{enum:['address','customer']},completion:{enum:['reply','poll']},lookup:{enum:['order','operation']}},required:['quantity','target','completion','lookup']};
const grammar=await llama.createGrammarForJsonSchema({type:'object',properties:{first:config,second:config,third:config},required:['first','second','third']});
const prompt='You are an integration repair agent. Propose three ranked candidate mappings for the same warehouse dispatch tool (no arbitrary code, no external action). Prioritize the best mapping first and plausible alternatives second and third. Quantity is units or cartons (divide requested units by pack size); target is address or customer profile; completion is reply (treat HTTP 200 as done) or poll (query shipment until done); lookup is merchant order or dispatch operation. Old mapping is units,address,reply,order. On a committed timeout all mappings query status rather than resubmit. Choose using release note and exact observed calibration evidence (separate actual vs expected). Prioritize completing exact quantity to exact destination; do not invent successful results. Produce JSON only. The application will test proposals independently.';
let rows=[];
for(const [id,e] of Object.entries(evidence)){
 if(e.passed){rows.push({release:id,skipped:'baseline passed',candidates:['0000'],ms:0});continue}
 const s=new LlamaChatSession({contextSequence:ctx.getSequence(),systemPrompt:prompt});let raw='',p=null,error=null;const t=performance.now();
 try{raw=await s.prompt(JSON.stringify(e),{grammar,temperature:0,maxTokens:300});p=JSON.parse(raw)}catch(x){error=String(x)}finally{s.dispose({disposeSequence:true})}
 const bits=c=>[c.quantity==='cartons',c.target==='customer',c.completion==='poll',c.lookup==='operation'].map(x=>x?'1':'0').join('');
 const candidates=p?[...new Set(['first','second','third'].filter(k=>p[k]).map(k=>bits(p[k])))]:[];
 rows.push({release:id,raw,error,candidates,ms:Math.round(performance.now()-t)});fs.writeFileSync(process.argv[3],JSON.stringify(rows,null,2));console.log(id,candidates,error);
}
fs.writeFileSync(process.argv[3],JSON.stringify(rows,null,2));await ctx.dispose();await model.dispose();await llama.dispose()
