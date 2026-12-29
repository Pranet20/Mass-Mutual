import axios from 'axios';

// Use the authenticated client. Never put a session token in browser history.
export async function privateReport(path, filename) {
  const tab = filename ? null : window.open('about:blank', '_blank');
  if (!filename && !tab) throw new Error('Enable pop-ups to view this report.');
  if (tab) tab.opener = null;
  try {
    const { data } = await axios.get(path, { responseType: 'blob' });
    const url = URL.createObjectURL(data);
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    if (tab) {
      tab.location.replace(url);
    } else {
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      link.click();
    }
  } catch {
    tab?.close();
    throw new Error('Report unavailable. Check your session and try again.');
  }
}
