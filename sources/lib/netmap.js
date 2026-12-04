/* netmap.js: ο χάρτης δικτύου του TSO (tso/50_map.php). Απαιτεί το Leaflet (lib/leaflet/leaflet.js).
 * netMap(elementId, rows): rows = οι γραμμές της sp_tso_map_data (Kind = 'Transformer' | 'Meter').
 * Όλα τα κείμενα των popup μπαίνουν ως κόμβοι κειμένου (textContent), ποτέ ως HTML. */
function netMap(elementId, rows) {
  var map = L.map(elementId, { zoomSnap: 0.25 });
  // Φόντο: Esri World Street Map. Οι κύριες ετικέτες είναι στα ελληνικά/αγγλικά (Κερύνεια, Αμμόχωστος, Nicosia),
  // τα τουρκικά ονόματα φαίνονται μόνο ως μικρές γκρι δευτερεύουσες ετικέτες. Το στάνταρ πλακίδιο του OSM και το
  // CARTO (απαιτεί πλέον κλειδί API) δεν κάλυπταν την απαίτηση. Αν δεν φορτώσει (offline), τα υπόλοιπα στρώματα φαίνονται.
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19,
    attribution: 'Tiles &copy; Esri &mdash; Source: Esri, HERE, Garmin, FAO, NOAA, USGS, &copy; OpenStreetMap contributors'
  }).addTo(map);

  // Περιοχές υπό τουρκική κατοχή και νεκρή ζώνη του ΟΗΕ: ακριβή περιγράμματα από το OpenStreetMap (lib/cyprus_zones.js,
  // απλοποιημένα στα ~45 m), μόνο για προσανατολισμό: το δίκτυο της ΑΗΚ καλύπτει μόνο τις ελεγχόμενες περιοχές.
  var zones = (typeof CY_ZONES !== 'undefined') ? CY_ZONES : { occupied: [], buffer: [] };
  var buf = L.polygon(zones.buffer, { color: '#4a7fa5', weight: 1, fillColor: '#8fb8d8', fillOpacity: 0.45, interactive: false }).addTo(map);
  var occ = L.polygon(zones.occupied, { color: '#777', weight: 1, dashArray: '5 5', fillColor: '#888', fillOpacity: 0.3,
                                        interactive: false }).addTo(map);
  L.circleMarker([35.27, 33.55], { radius: 0, opacity: 0, fillOpacity: 0, interactive: false }).addTo(map)
    .bindTooltip('Περιοχές υπό τουρκική κατοχή', { permanent: true, direction: 'center', className: 'occ-label' });
  L.circleMarker([35.05, 33.53], { radius: 0, opacity: 0, fillOpacity: 0, interactive: false }).addTo(map)
    .bindTooltip('Νεκρή ζώνη (ΟΗΕ)', { permanent: true, direction: 'center', className: 'occ-label' });
  function hatch() {   // διαγράμμιση με SVG pattern (μετά το fitBounds, όταν υπάρχει το στοιχείο SVG)· αλλιώς μένει το γκρι γέμισμα
   try {
    var svg = occ.getElement().ownerSVGElement;
    var ns = 'http://www.w3.org/2000/svg';
    var defs = document.createElementNS(ns, 'defs');
    var pat = document.createElementNS(ns, 'pattern');
    pat.setAttribute('id', 'occ-hatch'); pat.setAttribute('width', '8'); pat.setAttribute('height', '8');
    pat.setAttribute('patternUnits', 'userSpaceOnUse'); pat.setAttribute('patternTransform', 'rotate(45)');
    var ln = document.createElementNS(ns, 'line');
    ln.setAttribute('x1', '0'); ln.setAttribute('y1', '0'); ln.setAttribute('x2', '0'); ln.setAttribute('y2', '8');
    ln.setAttribute('stroke', '#777'); ln.setAttribute('stroke-width', '2');
    pat.appendChild(ln); defs.appendChild(pat); svg.insertBefore(defs, svg.firstChild);
    occ.getElement().setAttribute('fill', 'url(#occ-hatch)');
    occ.getElement().setAttribute('fill-opacity', '0.45');
   } catch (e) { /* μένει το απλό γκρι γέμισμα */ }
  }

  function popup(lines) {
    var box = document.createElement('div');
    lines.forEach(function (ln, i) {
      if (i) { box.appendChild(document.createElement('br')); }
      if (i === 0) {
        var b = document.createElement('strong'); b.textContent = ln; box.appendChild(b);
      } else { box.appendChild(document.createTextNode(ln)); }
    });
    return box;
  }
  function kwh(v) { return v === null ? '-' : Number(v).toLocaleString('el-GR', { maximumFractionDigits: 2 }) + ' kWh'; }

  var fences = L.layerGroup(), trafos = L.layerGroup(), meters = L.layerGroup();
  var statusColor = { 'Active': '#2e8b3d', 'Pending confirmation': '#e08a00', 'Retired': '#777777' };
  var all = [];

  rows.forEach(function (r) {
    var lat = Number(r.Latitude), lon = Number(r.Longitude);
    if (r.Kind === 'Transformer') {
      // Η ρίζα (όλη η Κύπρος) δεν σχεδιάζεται: το ορθογώνιό της θα κάλυπτε και τα κατεχόμενα.
      if (r.ParentId === null) { return; }
      var leaf = r.IsLeaf === true || r.IsLeaf === 1 || r.IsLeaf === '1';
      var level = Number(r.Level) + 1;               // η procedure μετρά από 0 (ρίζα)
      var district = level === 2;
      var b = [[Number(r.MinLat), Number(r.MinLon)], [Number(r.MaxLat), Number(r.MaxLon)]];
      var rect = L.rectangle(b, leaf
        ? { color: '#1f5fa8', weight: 1, opacity: 0.7, fillColor: '#1f5fa8', fillOpacity: 0.08 }
        : { color: district ? '#7a3b9c' : '#16899a', weight: 1, opacity: 0.8, dashArray: '5 5', fill: false });
      rect.bindPopup(popup([r.Name, 'Γεωφράκτης επιπέδου ' + level]));
      fences.addLayer(rect);
      all.push(b[0], b[1]);
      var st = district ? { radius: 10, color: '#fff', weight: 2, fillColor: '#7a3b9c', fillOpacity: 0.95 }
             : leaf     ? { radius: 5,  color: '#fff', weight: 1.5, fillColor: '#1f5fa8', fillOpacity: 0.95 }
                        : { radius: 7,  color: '#fff', weight: 2, fillColor: '#16899a', fillOpacity: 0.95 };
      var mk = L.circleMarker([lat, lon], st);
      mk.bindPopup(popup([r.Name, 'Επίπεδο: ' + level + (leaf ? ' (φύλλο)' : district ? ' (επαρχία)' : ' (υποσταθμός)'),
                          'Import: ' + kwh(r.ImportKWh), 'Export: ' + kwh(r.ExportKWh)]));
      trafos.addLayer(mk);
    } else if (r.Kind === 'Meter') {
      var c = L.circleMarker([lat, lon], { radius: 3, color: '#333', weight: 0.6, fillOpacity: 0.9,
                                           fillColor: statusColor[r.Status] || '#999999' });
      c.bindPopup(popup(['Μετρητής ' + r.SerialNumber, 'Κατάσταση: ' + r.Status, 'Μετασχηματιστής #' + r.TransformerID]));
      meters.addLayer(c);
      all.push([lat, lon]);
    }
  });

  fences.addTo(map); meters.addTo(map); trafos.addTo(map);
  L.control.layers(null, { 'Γεωφράκτες': fences, 'Μετρητές': meters, 'Μετασχηματιστές': trafos }).addTo(map);
  // Προσαρμογή στο δίκτυο (μόνο ελεγχόμενες περιοχές)· χωρίς δεδομένα, το νότιο τμήμα της Κύπρου.
  map.fitBounds(all.length ? all : [[34.55, 32.25], [35.17, 34.1]], { padding: [20, 20] });
  hatch();
  return map;
}
