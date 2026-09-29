export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

// history: earlier turns as [{ role: 'user' | 'assistant', content }], oldest first
export async function sendMessage(message, history = []) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message, history }),
    });

    if (!response.ok) {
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
      throw new Error(`Server error (${response.status}): ${errorDetail}`);
    }

    const data = await response.json();
    return data.response;
  } catch (error) {
    if (error.name === 'TypeError') {
      throw new Error(`Unable to connect to backend server. Make sure FastAPI is running on ${API_BASE_URL}`);
    }
    throw error;
  }
}
