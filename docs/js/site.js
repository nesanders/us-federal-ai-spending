(function () {
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const big = n => '$' + (Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(n % 1e6 ? 1 : 0) + 'M' : Math.abs(n) >= 1e3 ? Math.round(n / 1e3) + 'K' : Math.round(n));
  const full = (n, f) => f === 'money' ? '$' + Math.round(n).toLocaleString('en-US') : n.toLocaleString('en-US');
  const monthName = s => /^\d{4}-\d\d$/.test(s) ? new Date(s + '-15T00:00Z').toLocaleString('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' }) : s;
  const charts = [];

  // Vertical guide line at the hovered point.
  const crosshair = { id: 'crosshair', beforeDatasetsDraw(c) {
    const a = c.tooltip && c.tooltip.getActiveElements();
    if (c.config.type !== 'line' || !a || !a.length) return;
    const x = a[0].element.x, g = c.ctx;
    g.save(); g.strokeStyle = css('--baseline'); g.beginPath(); g.moveTo(x, c.chartArea.top); g.lineTo(x, c.chartArea.bottom); g.stroke(); g.restore();
  } };

  function draw(holder) {
    const d = JSON.parse(holder.querySelector('script').textContent);
    const bar = d.kind === 'bar', yearly = d.labels.length < 6;
    const series = d.series.filter(s => s.values.some(Boolean));
    const color = s => css('--v' + s.slot);
    if (series.length > 1 && !holder.previousElementSibling.classList.contains('legend')) {
      const ul = document.createElement('ul'); ul.className = 'legend' + (bar ? ' bars' : '');
      series.forEach(s => {
        const li = document.createElement('li'), a = document.createElement(s.href ? 'a' : 'span'), i = document.createElement('i');
        if (s.href) a.href = s.href; i.style.background = 'var(--v' + s.slot + ')'; a.append(i, s.name); li.append(a); ul.append(li);
      });
      holder.before(ul);
    }
    const tick = { color: css('--text-secondary'), font: { family: '"IBM Plex Sans", sans-serif', size: 12 } };
    const val = { beginAtZero: true, stacked: bar, border: { display: false }, grid: { color: css('--gridline') }, ticks: { ...tick, precision: 0, maxTicksLimit: 6, callback: v => d.fmt === 'money' ? big(v) : v.toLocaleString('en-US') } };
    const cat = { stacked: bar, border: { color: css('--baseline') }, grid: { display: false }, ticks: bar ? { ...tick, autoSkip: false } : { ...tick, maxRotation: 0, autoSkipPadding: 24, callback(v) { return monthName(this.getLabelForValue(v)); } } };
    charts.push(new Chart(holder.querySelector('canvas'), {
      type: d.kind, plugins: [crosshair],
      data: { labels: d.labels, datasets: series.map(s => bar
        ? { label: s.name, data: s.values, backgroundColor: color(s), borderColor: css('--surface-1'), borderWidth: { right: 2 }, maxBarThickness: 22 }
        : { label: s.name, data: s.values, borderColor: color(s), backgroundColor: color(s), borderWidth: 2, stepped: yearly ? false : 'after', pointRadius: yearly ? 4 : 0, pointHoverRadius: 5, pointBorderColor: css('--surface-1'), pointBorderWidth: yearly ? 1 : 0 }) },
      options: {
        responsive: true, maintainAspectRatio: false, animation: false, indexAxis: bar ? 'y' : 'x', interaction: { mode: 'index', intersect: false, axis: bar ? 'y' : 'x' },
        scales: bar ? { x: val, y: cat } : { x: cat, y: val },
        plugins: { legend: { display: false }, tooltip: { backgroundColor: css('--surface-1'), titleColor: css('--text-primary'), bodyColor: css('--text-secondary'), borderColor: css('--baseline'), borderWidth: 1, padding: 10, boxPadding: 4,
          itemSort: (a, b) => b.raw - a.raw, filter: i => !bar || i.raw !== 0, callbacks: { title: i => i.length ? monthName(i[0].label) : '', label: i => ' ' + i.dataset.label + ': ' + full(i.raw, d.fmt) } } }
      }
    }));
  }
  const holders = [...document.querySelectorAll('.chart-holder')];
  const drawAll = () => { charts.splice(0).forEach(c => c.destroy()); holders.forEach(draw); };
  drawAll();
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', drawAll);

  document.querySelectorAll('.table-block').forEach(block => {
    const body = block.querySelector('tbody'), heads = [...block.querySelectorAll('th')];
    heads.forEach((th, i) => th.querySelector('button').addEventListener('click', () => {
      const num = th.classList.contains('num');
      const dir = th.getAttribute('aria-sort') ? (th.getAttribute('aria-sort') === 'ascending' ? -1 : 1) : (num ? -1 : 1);
      heads.forEach(x => x.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending');
      const key = r => { const c = r.cells[i], s = c.dataset.sort ?? c.textContent; return num || c.dataset.sort !== undefined ? parseFloat(String(s).replace(/[$,]/g, '')) || 0 : s.toLowerCase(); };
      [...body.rows].map(r => [key(r), r]).sort((a, b) => (a[0] > b[0] ? 1 : a[0] < b[0] ? -1 : 0) * dir).forEach(x => body.append(x[1]));
    }));
    const f = block.querySelector('.table-filter');
    if (f) f.addEventListener('input', () => { const q = f.value.toLowerCase(); [...body.rows].forEach(r => { r.hidden = !r.textContent.toLowerCase().includes(q); }); });
  });
})();
