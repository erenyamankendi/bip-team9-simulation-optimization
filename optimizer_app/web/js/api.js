async function call(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw Object.assign(new Error('offline'), { code: 'offline' });
  }
  const data = await response.json();
  if (!response.ok) throw Object.assign(new Error(data.error.detail), { code: data.error.code, detail: data.error.detail });
  return data;
}

export const get = (path) => call(path);
export const post = (path, body = {}) => call(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
