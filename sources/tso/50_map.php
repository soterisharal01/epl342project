<?php // MENU: Χάρτης δικτύου
// =====================================================================
// tso/50_map.php : TSO-6 (bonus) χάρτης Leaflet: γεωφράκτες, μετασχηματιστές, μετρητές.
// Procedure: sp_tso_map_data (ένα result set, στήλη Kind = 'Transformer' | 'Meter').
// Το Leaflet 1.9.4 είναι αντιγραμμένο στο sources/lib/leaflet/ (δουλεύει χωρίς δίκτυο).
// Τα πλακίδια του χάρτη (Esri World Street Map, ετικέτες στα ελληνικά/αγγλικά) φορτώνουν μόνο
// online. Offline φαίνονται κανονικά τα διανυσματικά στρώματα πάνω σε κενό φόντο. Ο κώδικας του χάρτη είναι στο
// sources/lib/netmap.js (netMap), ώστε να δοκιμάζεται και χωρίς βάση.
// Τα δεδομένα περνούν στη σελίδα ως JSON (json_encode με HEX σημαίες), και όλα τα κείμενα
// των popup φτιάχνονται με κόμβους κειμένου (textContent), όχι με innerHTML.
// =====================================================================
require_once __DIR__ . '/../layout.php';
require_role('TSO');

page_header('Χάρτης δικτύου');
$rows = call_proc('sp_tso_map_data', [uid()]);
if ($rows === false) {
    echo '<p class="error">' . h(last_error()) . '</p>';
    page_footer();
    exit;
}
$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT | JSON_UNESCAPED_UNICODE | JSON_PARTIAL_OUTPUT_ON_ERROR;
$data = json_encode(array_values($rows), $flags);
?>
<link rel="stylesheet" href="<?= h(url('lib/leaflet/leaflet.css')) ?>">
<style>
  #netmap { height: 75vh; min-height: 460px; border: 1px solid #bbb; background: #eef1f4; }
  .legend-note { font-size: .9em; margin: .5em 0; }
  .occ-label { background: rgba(255,255,255,.85); border: 1px solid #888; color: #444; font-size: 12px;
               font-weight: 600; padding: 2px 6px; box-shadow: none; }
</style>
<p class="legend-note">Μεγάλοι μοβ κύκλοι: μετασχηματιστές επαρχίας. Τιρκουάζ: υποσταθμοί μέσης τάσης.
  Μπλε κύκλοι: μετασχηματιστές-φύλλα χαμηλής τάσης (γειτονιά ή χωριό). Μικροί κύκλοι: μετρητές
  (πράσινο = Active, πορτοκαλί = Pending confirmation, γκρι = Retired). Λεπτά ορθογώνια: γεωφράκτες.
  Το γκρι διαγραμμισμένο τμήμα είναι οι περιοχές υπό τουρκική κατοχή και η γαλάζια λωρίδα η νεκρή ζώνη του ΟΗΕ: το δίκτυο της ΑΗΚ καλύπτει μόνο τις
  ελεγχόμενες από τη Δημοκρατία περιοχές. Χωρίς σύνδεση στο διαδίκτυο λείπει μόνο το φόντο του χάρτη.</p>
<div id="netmap"></div>
<script src="<?= h(url('lib/leaflet/leaflet.js')) ?>"></script>
<script src="<?= h(url('lib/cyprus_zones.js')) ?>"></script>
<script src="<?= h(url('lib/netmap.js')) ?>"></script>
<script>netMap('netmap', <?= $data ?: '[]' ?>);</script>
<?php page_footer();
