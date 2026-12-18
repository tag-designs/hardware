// Save one PCBWay order: run in the order's detail page,
// https://member.pcbway.com/Order/GroupDetail?GroupId=<n>, through Claude in
// Chrome's javascript tool, as `await (<this function>)()`.
//
// It saves the page's text as pcbway__<order>__details.txt, with one line per
// board appended from its "View" link (layers, size, solder mask and
// silkscreen colour, which the page shows only in a popup). It then fetches
// every file the order was given (gerber zip, BOM, centroid), once per
// product, and saves each as pcbway__<order>__<product>__<file name>, where
// <product> is the Product No. above the link (W... a board, T-... its
// assembly). The files land in Chrome's download folder; fab-file.sh moves
// them.
//
// Read only: it follows the page's own links and nothing else. Returns
// 'NOT LOADED' and saves nothing when the page has not loaded. It waits 2.5 s
// at the end: navigating sooner cancels downloads still being written.
async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  for (let i = 0; i < 40 && !/Product No\.:/.test(document.body.innerText); i++) await sleep(500);
  await sleep(500);
  if (!/Product No\.:/.test(document.body.innerText)) return 'NOT LOADED';
  const order = (document.body.innerText.match(/Order Number:\s*(\S+)/) || [])[1];
  const save = (blob, name) => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  // Walk the page in order: a "View" link precedes its product's number, and
  // file links follow it.
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  let product = 'none', pendingView = null, node;
  const views = [], files = [], seen = new Set();
  while ((node = walk.nextNode())) {
    if (node.nodeType === Node.TEXT_NODE) {
      const m = node.textContent.match(/Product No\.:\s*(\S+)/);
      if (m) {
        product = m[1];
        if (pendingView) { views.push(`${product}: ${pendingView}`); pendingView = null; }
      }
    } else if (node.tagName === 'A') {
      const click = node.getAttribute('onclick') || '';
      if (click.startsWith('showgerberimg(')) {
        const args = [...click.matchAll(/'([^']*)'/g)].map((x) => x[1]);
        const [layers, h, w, mask, silk] = args.slice(2);
        pendingView = `layers ${layers}, ${h} x ${w} mm, solder mask ${mask}, silkscreen ${silk}`;
      } else if (/\.s3[.-][\w.-]*amazonaws\.com\//.test(node.href)) {  // pcb-files, or pcbwayfile before 2026
        const u = new URL(node.href);
        const key = product + u.pathname;
        if (seen.has(key)) continue;
        seen.add(key);
        const cd = u.searchParams.get('response-content-disposition') || '';
        const fn = (cd.match(/filename\*?=(?:UTF-8'')?"?([^";]+)/i) || [])[1];
        files.push({ product, name: fn ? decodeURIComponent(fn) : node.textContent.trim(), href: node.href });
      }
    }
  }
  const text = document.body.innerText + '\n\nGerber View (from each board\'s View link)\n' + views.join('\n') + '\n';
  save(new Blob([text], { type: 'text/plain' }), `pcbway__${order}__details.txt`);

  const report = [];
  for (const f of files) {
    try {
      const r = await fetch(f.href);
      const blob = await r.blob();
      save(blob, `pcbway__${order}__${f.product}__${f.name}`);
      report.push(`${f.product} ${f.name} ${blob.size} ${r.status}`);
    } catch (e) {
      report.push(`${f.product} ${f.name} ERR ${e}`);
    }
    await sleep(400);
  }
  await sleep(2500);
  return order + '\n' + views.join('\n') + '\n' + report.join('\n');
}
