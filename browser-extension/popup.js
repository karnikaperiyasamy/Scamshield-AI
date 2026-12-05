const API_URL = 'http://127.0.0.1:8010/api/v1/extensions/reach/browser-check';

document.addEventListener('DOMContentLoaded', () => {
  const urlBox = document.getElementById('urlBox');
  const checkBtn = document.getElementById('checkBtn');
  const resultBox = document.getElementById('result');
  let activeUrl = '';
  let activeTitle = '';

  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const tab = tabs && tabs[0];
    if (!tab || !tab.url) {
      urlBox.textContent = 'No inspectable URL on this tab.';
      checkBtn.disabled = true;
      return;
    }
    activeUrl = tab.url;
    activeTitle = tab.title || '';
    urlBox.textContent = activeUrl;
  });

  checkBtn.addEventListener('click', async () => {
    if (!activeUrl) return;
    checkBtn.disabled = true;
    checkBtn.textContent = 'Checking…';
    resultBox.style.display = 'none';
    try {
      const resp = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: activeUrl, page_title: activeTitle }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        resultBox.textContent = data.detail || 'Check unavailable.';
        resultBox.style.display = 'block';
        return;
      }
      const cls =
        data.risk_category === 'HIGH RISK'
          ? 'high'
          : data.risk_category === 'SUSPICIOUS INDICATORS FOUND'
          ? 'warn'
          : 'low';
      resultBox.innerHTML = '';
      const badge = document.createElement('div');
      badge.className = `badge ${cls}`;
      badge.textContent = `${data.risk_category} (${data.risk_score}/100)`;
      const p = document.createElement('p');
      p.textContent = data.explanation;
      resultBox.appendChild(badge);
      resultBox.appendChild(p);
      resultBox.style.display = 'block';
    } catch {
      resultBox.textContent = 'Unable to connect to local SafeSphere AI server (127.0.0.1:8010).';
      resultBox.style.display = 'block';
    } finally {
      checkBtn.disabled = false;
      checkBtn.textContent = 'Check Current Website';
    }
  });
});
