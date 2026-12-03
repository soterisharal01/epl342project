"""Places of the grid (MAP-1): centres of the leaf neighbourhoods/villages, shared by large.py and fetch_osm.py.

Centres are approximate. The real positions of premises, meters and transformers come from the OpenStreetMap
building snapshot data/gen/osm_buildings.json (see fetch_osm.py); a leaf square is +-H around its centre.
"""
H = 0.0067                         # half side of the square in which a leaf takes its buildings (about 1.5 km)
# base leaves (ids 4, 5, 6 in 00_base.sql): key, centre, fixed box (the TSO tests rely on the 4/5 edge at 35.16, 33.37)
BASE_LEAVES = {
    4: ('BASE4', 'Αγλαντζιά', (35.13, 33.37, 35.16, 33.40)),
    5: ('BASE5', 'Άγιος Αντώνιος', (35.16, 33.36, 35.17, 33.374)),
    6: ('BASE6', 'Λεμεσός Κέντρο (Άγιος Νικόλαος)', (34.69, 33.016, 34.705, 33.034)),
}
# (substation, parent, city code, [(greek name, latin name, centroid lat, centroid lon), ...])
MIDS = [
    ('A', 2, 'NIC', [('Λακατάμια', 'LAKATAMIA', 35.100, 33.318), ('Λατσιά', 'LATSIA', 35.108, 33.380),
                     ('Έγκωμη', 'EGKOMI', 35.150, 33.322), ('Στρόβολος', 'STROVOLOS', 35.131, 33.347),
                     ('Ακρόπολη', 'AKROPOLI', 35.123, 33.322), ('Ανθούπολη', 'ANTHOUPOLI', 35.108, 33.345)]),
    ('B', 2, 'NIC', [('Τσέρι', 'TSERI', 35.075, 33.322), ('Γέρι', 'GERI', 35.113, 33.420),
                     ('Δάλι', 'DALI', 35.014, 33.401), ('Λακατάμια Βόρεια', 'LAKATAMIA-N', 35.124, 33.304),
                     ('Αλάμπρα', 'ALAMBRA', 35.042, 33.442), ('Νήσου', 'NISOU', 35.059, 33.419)]),
    ('C', 3, 'LIM', [('Ζακάκι', 'ZAKAKI', 34.666, 33.005), ('Ύψωνας', 'YPSONAS', 34.663, 32.96),
                     ('Τραχώνι', 'TRACHONI', 34.68, 33.008), ('Λινόπετρα', 'LINOPETRA', 34.702, 32.972),
                     ('Μέσα Γειτονιά', 'MESA-GEITONIA', 34.712, 33.012), ('Κάτω Πολεμίδια', 'KATO-POLEMIDIA', 34.715, 33.040)]),
    ('D', 3, 'LIM', [('Άγιος Αθανάσιος', 'AG-ATHANASIOS', 34.703, 33.088), ('Γερμασόγεια', 'GERMASOGEIA', 34.722, 33.102),
                     ('Άγιος Τύχωνας', 'AG-TYCHONAS', 34.723, 33.136), ('Άνω Πολεμίδια', 'ANO-POLEMIDIA', 34.728, 33.057)]),
]
# new L2 districts (ids appended after the leaves). The district transformer sits at the seat of the district (town centre).
SEAT = {'LAR': (34.935, 33.615), 'PAF': (34.778, 32.437), 'FAM': (35.020, 33.990)}
DISTRICTS = [
    ('Επαρχία Λάρνακας', 'LAR', 'Λάρνακα', [('Αραδίππου', 'ARADIPPOU', 34.937, 33.597), ('Λιβάδια', 'LIVADIA', 34.935, 33.620),
                                           ('Δρομολαξιά', 'DROMOLAXIA', 34.91, 33.603), ('Ορόκλινη', 'OROKLINI', 34.975, 33.655),
                                           ('Κίτι', 'KITI', 34.829, 33.581), ('Λάρνακα Κέντρο', 'LARNACA-CEN', 34.915, 33.630)]),
    ('Επαρχία Πάφου', 'PAF', 'Πάφος', [('Κάτω Πάφος', 'KATO-PAFOS', 34.762, 32.425), ('Γεροσκήπου', 'GEROSKIPOU', 34.765, 32.455),
                                      ('Χλώρακα', 'CHLORAKAS', 34.795, 32.420), ('Πέγεια', 'PEYIA', 34.88, 32.382),
                                      ('Έμπα', 'EMBA', 34.818, 32.430), ('Τίμη', 'TIMI', 34.729, 32.513)]),
    ('Επαρχία Αμμοχώστου (ελεύθερη)', 'FAM', 'Αμμόχωστος', [('Παραλίμνι', 'PARALIMNI', 35.040, 33.980), ('Αγία Νάπα', 'AYIA-NAPA', 34.995, 34.000),
                                                          ('Δερύνεια', 'DERYNEIA', 35.058, 33.960), ('Σωτήρα', 'SOTIRA', 35.055, 33.975),
                                                          ('Φρενάρος', 'FRENAROS', 35.037, 33.916), ('Πρωταράς', 'PROTARAS', 35.012, 34.052)]),
]


