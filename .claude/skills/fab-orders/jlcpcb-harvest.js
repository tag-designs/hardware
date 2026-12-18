// Save one JLCPCB order: run in the order's details page,
// https://jlcpcb.com/user-center/orderDetails/?batchNum=<W...>, through
// Claude in Chrome's javascript tool, as `await (<this function>)()`.
//
// It saves the page's text as jlc__<batch>__details.txt, then fetches every
// file the order was given (the uploaded gerber zip, and each assembly's BOM
// and CPL) and saves each as jlc__<batch>__<item>__<file name>, where <item>
// is the order number shown above the link (Y..., P..., SMT..., SO...). The
// files land in Chrome's download folder; fab-file.sh jlcpcb <batch> <n> moves them.
//
// Read only: it follows the page's own download links and nothing else.
// Returns 'NOT LOADED' and saves nothing when the items have not loaded
// (the page sometimes shows "No Data"; reload it). It waits 2.5 s at the end:
// navigating sooner cancels downloads still being written.
async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  for (let i = 0; i < 40 && !/Order Number:/.test(document.body.innerText); i++) await sleep(500);
  await sleep(800);
  if (!/Order Number:/.test(document.body.innerText)) return 'NOT LOADED';
  const batch = new URLSearchParams(location.search).get('batchNum');
  const main = document.querySelector('main');
  const save = (blob, name) => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };
  save(new Blob([main.innerText], { type: 'text/plain' }), `jlc__${batch}__details.txt`);

  // Each file link follows the "Order Number:" of its item, in page order.
  const walk = document.createTreeWalker(main, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
  let item = 'none', want = false, node;
  const files = [];
  while ((node = walk.nextNode())) {
    if (node.nodeType === Node.TEXT_NODE) {
      const s = node.textContent.trim();
      if (!s) continue;
      const m = s.match(/Order Number:\s*(\S*)/);
      if (m) { if (m[1]) item = m[1]; else want = true; }
      else if (want) { item = s; want = false; }
    } else if (node.tagName === 'A' && /\/file\//.test(node.href) &&
               !/^(Download|Production file)$/i.test(node.textContent.trim())) {
      files.push({ item, name: node.textContent.trim(), href: node.href });
    }
  }

  const report = [];
  for (const f of files) {
    try {
      const r = await fetch(f.href, { credentials: 'include' });
      const cd = r.headers.get('content-disposition') || '';
      let fn = (cd.match(/filename\*?=(?:UTF-8'')?"?([^";]+)/i) || [])[1];
      fn = fn ? decodeURIComponent(fn) : f.name;
      const blob = await r.blob();
      save(blob, `jlc__${batch}__${f.item}__${fn}`);
      report.push(`${f.item} ${fn} ${blob.size} ${r.status}`);
    } catch (e) {
      report.push(`${f.item} ${f.name} ERR ${e}`);
    }
    await sleep(400);
  }
  await sleep(2500);
  return batch + '\n' + report.join('\n');
}
