import {getLlama,LlamaCompletion} from 'node-llama-cpp'
import readline from 'node:readline'
const llama=await getLlama({gpu:false,build:"never"})
const model=await llama.loadModel({modelPath:process.argv[2]})
const ctx=await model.createContext({contextSize:2048,threads:4})
const seq=ctx.getSequence()
const llm=new LlamaCompletion({contextSequence:seq})
const grammar=await llama.getGrammarFor("json")
const answerGrammar=await llama.createGrammarForJsonSchema({type:"object",properties:{names:{type:"array",items:{type:"string"}}},required:["names"],additionalProperties:false})
for await (const line of readline.createInterface({input:process.stdin})){
 const [s,p,stage,seed=42,temp=0]=JSON.parse(line)
 const prompt='<|im_start|>system\n'+s+'<|im_end|>\n<|im_start|>user\n'+p+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
 const prop=stage==='proposal'
 const response=await llm.generateCompletion(model.tokenize(prompt,true),{maxTokens:prop?220:42,temperature:prop?.6:temp,seed,grammar:prop?grammar:(process.argv[3]==='typed'?answerGrammar:undefined),customStopTriggers:['<|im_end|>']})
 console.log('OUTPUT:'+JSON.stringify(response))
}
await ctx.dispose()
