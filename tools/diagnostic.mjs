import { getLlama, LlamaCompletion } from 'node-llama-cpp'
import { readFileSync } from 'node:fs'
const [system,question,cfg] = JSON.parse(readFileSync(0,'utf8'))
const llama = await getLlama({gpu:false,build:"never"})
const model = await llama.loadModel({modelPath:process.argv[2]})
const ctx = await model.createContext({contextSize:cfg.context,threads:4})
try {
  const seq = ctx.getSequence()
  const grammar = await llama.createGrammarForJsonSchema(cfg.schema)
  const prompt = '<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+question+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
  const tokens = model.tokenize(prompt,true)
  if (tokens.length+cfg.max_tokens>cfg.context) throw Error("Input too long")
  const raw = await new LlamaCompletion({contextSequence:seq}).generateCompletion(tokens,{
    maxTokens:cfg.max_tokens,temperature:cfg.temperature,seed:cfg.seed,grammar,customStopTriggers:['<|im_end|>']})
  console.log(JSON.stringify({raw,prompt_eval_count:seq.tokenMeter.usedInputTokens,eval_count:seq.tokenMeter.usedOutputTokens}))
} finally { await ctx.dispose() }
