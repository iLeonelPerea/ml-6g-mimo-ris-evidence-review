// Reference set of IEEE Xplore: in the console of ieeexplore.ieee.org, await __collectAll(), then call __export().

window.__J = ["IEEE Journal on Selected Areas in Communications", "IEEE Transactions on Wireless Communications",
  "IEEE Transactions on Communications", "IEEE Transactions on Signal Processing",
  "IEEE Journal of Selected Topics in Signal Processing", "IEEE Transactions on Vehicular Technology",
  "IEEE Transactions on Cognitive Communications and Networking",
  "IEEE Transactions on Machine Learning in Communications and Networking",
  "IEEE Transactions on Green Communications and Networking", "IEEE Internet of Things Journal",
  "IEEE Transactions on Mobile Computing", "IEEE Open Journal of the Communications Society",
  "IEEE Wireless Communications Letters", "IEEE Communications Letters"];

window.__xs = async function (q, page = 1, rows = 100, refs = null) {
  const body = {action: 'search', queryText: q, highlight: false, matchBoolean: true, returnFacets: ['ALL'],
    returnType: 'SEARCH', matchPubs: true, ranges: ['2024_2026_Year'], rowsPerPage: rows, pageNumber: page,
    refinements: refs || window.__J.map(t => 'PublicationTitle:' + t)};
  const r = await window.fetch('/rest/search', {method: 'POST',
    headers: {'Content-Type': 'application/json', 'Accept': 'application/json'}, body: JSON.stringify(body)});
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
};

const F = t => t.map(x => '"Abstract":"' + x + '"').join(' OR ');
const L = ["machine learning", "deep learning", "neural network", "reinforcement learning", "federated learning",
  "transformer", "autoencoder", "convolutional"];
const B = ["MIMO", "multiple antennas", "antenna array"];
window.__Q = {
  RIS: [L, ["reconfigurable intelligent surface", "intelligent reflecting surface", "RIS", "IRS", "metasurface",
    "large intelligent surface"]],
  DET: [L, B, ["MIMO detection", "MIMO detector", "signal detection", "symbol detection", "data detection",
    "multiuser detection", "decoding", "demodulation", "demodulator", "equalization", "equalizer"]],
  CSI: [L, B, ["channel estimation", "channel estimator", "CSI feedback", "CSI compression", "channel feedback",
    "channel prediction", "CSI prediction", "channel modeling", "channel modelling", "channel generation",
    "CSI acquisition"]],
  BF: [L, B, ["beamforming", "precoding", "precoder", "beam training", "beam prediction", "beam selection",
    "beam management"]],
  OTFS: [L, ["OTFS", "orthogonal time frequency space"]],
  ISAC: [L, ["integrated sensing and communication", "integrated sensing and communications", "ISAC",
    "joint radar and communication", "joint communication and sensing"]],
  NTN: [L, ["satellite", "UAV", "unmanned aerial vehicle"], ["beam", "beamforming", "precoding", "power allocation",
    "power control", "resource allocation"]],
  FL: [["federated"], ["over-the-air", "AirComp", "analog aggregation"]]
};
window.__qtext = k => window.__Q[k].map(g => '(' + F(g) + ')').join(' AND ');

window.__X = {};
window.__log = {};
window.__collect = async function (k) {
  let page = 1, got = 0, total = null;
  while (true) {
    const d = await window.__xs(window.__qtext(k), page, 100);
    if (total === null) total = d.totalRecords;
    const recs = d.records || [];
    for (const r of recs) {
      const doi = (r.doi || ('an:' + r.articleNumber)).toLowerCase();
      const e = window.__X[doi] || (window.__X[doi] = {y: r.publicationYear, j: window.__J.indexOf(r.publicationTitle),
        ea: r.isEarlyAccess ? 1 : 0, an: r.articleNumber, q: []});
      if (!e.q.includes(k)) e.q.push(k);
    }
    got += recs.length;
    if (!recs.length || got >= total) break;
    page += 1;
    await new Promise(s => setTimeout(s, 1500));
  }
  window.__log[k] = {total, got, pages: page};
  return window.__log[k];
};

window.__collectAll = async function () {
  for (const k of Object.keys(window.__Q)) {
    await window.__collect(k);
    await new Promise(s => setTimeout(s, 1500));
  }
  return window.__log;
};

window.__export = function () {
  const code = {RIS: 'R', DET: 'D', CSI: 'C', BF: 'B', OTFS: 'O', ISAC: 'I', NTN: 'N', FL: 'F'};
  return Object.keys(window.__X).sort().map(k => [k.slice(8), window.__X[k].y, window.__X[k].j, window.__X[k].ea,
    window.__X[k].q.map(q => code[q]).join('')].join(',')).join('\n');
};
