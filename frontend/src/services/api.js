export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

async function readError(response) {
  let errorDetail = 'Failed to get response from server';
  try {
    const errorJson = await response.json();
    if (typeof errorJson.detail === 'string') {
      errorDetail = errorJson.detail;
    } else if (Array.isArray(errorJson.detail)) {
      // FastAPI validation errors, e.g. message too long
      errorDetail = errorJson.detail.map((d) => d.msg).join('; ');
    }
  } catch {
    // use default errorDetail
  }
  return new Error(`Server error (${response.status}): ${errorDetail}`);
}

/**
 * Stream a reply from /api/chat/stream.
 *
 * history: earlier turns as [{ role: 'user' | 'assistant', content }], oldest first
 * handlers: { onSources(sources), onToken(text), onError(message) }
 * signal: optional AbortSignal to cancel the request
 */
export async function streamMessage(message, history, handlers, signal) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message, history }),
      signal,
    });
  } catch (error) {
    if (error.name === 'TypeError') {
      throw new Error(`Unable to connect to backend server. Make sure FastAPI is running on ${API_BASE_URL}`);
    }
    throw error;
  }

  if (!response.ok) {
    throw await readError(response);
  }

  // The server sends one JSON event per line
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  const handleLine = (line) => {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    if (event.type === 'token') handlers.onToken?.(event.content);
    else if (event.type === 'sources') handlers.onSources?.(event.sources);
    else if (event.type === 'error') handlers.onError?.(event.message);
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split('\n');
    buffer = lines.pop();
    lines.forEach(handleLine);
  }
  handleLine(buffer + decoder.decode());
}
