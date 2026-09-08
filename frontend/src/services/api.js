const API_BASE_URL = 'http://127.0.0.1:8000';

export async function sendMessage(message) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message }),
    });

    if (!response.ok) {
      let errorDetail = 'Failed to get response from server';
      try {
        const errorJson = await response.json();
        errorDetail = errorJson.detail || errorDetail;
      } catch {
        // use default errorDetail
      }
      throw new Error(`Server error (${response.status}): ${errorDetail}`);
    }

    const data = await response.json();
    return data.response;
  } catch (error) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('Unable to connect to backend server. Make sure FastAPI is running on http://127.0.0.1:8000');
    }
    throw error;
  }
}
