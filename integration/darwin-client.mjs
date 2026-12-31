// Browser client. Proxy /api to Django on the same origin. Do not expose database credentials.
async function request(path, options = {}) {
  const response = await fetch('/api/' + path, {cache:'no-store', credentials:'same-origin', ...options});
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) throw new Error(body?.error || 'DARWIN HTTP ' + response.status);
  return body;
}
export const health = () => request('health');
export const history = async () => (await request('runs')).runs;
export const getRun = id => request('runs/' + encodeURIComponent(id));
export const policyUrl = id => '/api/runs/' + encodeURIComponent(id) + '/policy';
export async function launch({model='qwen3:8b', rounds=3, budget=96, pairs=0, scorer='exact'} = {}) {
  const {csrf, models} = await health();
  if (!models.includes(model)) throw new Error('Selected local Ollama model unavailable');
  return request('runs', {
    method: 'POST',
    headers: {'Content-Type':'application/json', 'X-CSRFToken':csrf},
    body: JSON.stringify({model, rounds, budget, pairs, scorer})
  });
}
export async function watch(id, onUpdate, signal) {
  while (!signal?.aborted) {
    const run = await getRun(id);
    if (signal?.aborted) break;
    onUpdate(run);
    if (['completed','failed'].includes(run.status)) return run;
    await new Promise(resolve => setTimeout(resolve, 1500));
  }
}
export const agentUrl = id => '/api/runs/' + encodeURIComponent(id) + '/agent.zip';
export const getMemory = id => request('runs/' + encodeURIComponent(id) + '/memory');
