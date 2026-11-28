#!/usr/bin/env python3
"""Check that the ERDPlus ER (docs/img/er/erdplus/mdms-er-final.erdplus) matches sql/create.sql (task DOC-6).

    python sql/tools/erdplus_check.py            # prints the problems and writes docs/img/er/erdplus/coverage.md
    python sql/tools/erdplus_check.py --quiet    # only the summary line

Exit code 0 when there is nothing to report, 1 otherwise. The checks, table by table:
  * the table is drawn: an entity (rectangle) with the same name, an M:N relationship (diamond) with the same
    name, or a multivalued attribute (double oval) of the owner entity;
  * entity: its non-foreign-key columns are exactly its attributes (parts of a composite attribute count);
    primary-key columns are key attributes (partial keys for weak entities);
  * every foreign key is a relationship between the two entities, identifying when the foreign key is part of the
    primary key of a weak entity, with the cardinality of the foreign key: the side of the referenced table is
    "one", mandatory when the column is NOT NULL; the side of the referencing table is "many", or "one" when
    the foreign key is also UNIQUE;
  * M:N table: one relationship joins its two referenced entities and carries its other columns as attributes;
  * and the other way round: every entity is a table and every relationship is a foreign key or an M:N table.
ERDPlus reads cardinalities across: the min/max stored for an entity is the mark drawn at that entity's end.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from er_diagram import parse  # noqa: E402  (same parser as the relational diagram)

SQL = os.path.join(ROOT, 'sql', 'create.sql')
ERD = os.path.join(ROOT, 'docs', 'img', 'er', 'erdplus', 'mdms-er-final.erdplus')
OUT = os.path.join(ROOT, 'docs', 'img', 'er', 'erdplus', 'coverage.md')

# multivalued tables: table -> (owner entity, attribute name in the diagram)
MULTIVALUED = {'CONSUMER_NOTIFICATION_CHANNEL': ('USER_ACCOUNT', 'NotificationChannel'),
               'METER_CONNECTED_PHASE': ('METER', 'ConnectedPhase')}


def load_erd(path):
    d = json.load(open(path, encoding='utf-8'))
    nodes = d['data']['nodes']
    by_id = {n['id']: n for n in nodes}
    kids = {}
    for n in nodes:
        if n.get('parentId'):
            kids.setdefault(n['parentId'], []).append(n)
    ents = {n['data']['label']: n for n in nodes if n['type'] == 'Entity'}
    rels = [n for n in nodes if n['type'] == 'Relationship']
    return by_id, kids, ents, rels


def attrs_of(kids, node):
    """attribute name -> types, composite parts flattened (the composite name itself is left out)"""
    out = {}
    for a in kids.get(node['id'], []):
        if a['type'] != 'Attribute':
            continue
        types = a['data'].get('types') or {}
        if isinstance(types, dict) and types.get('Multivalued'):
            continue                                          # a multivalued attribute is its own table
        if not isinstance(types, dict):
            types = {}
        parts = [k for k in kids.get(a['id'], []) if k['type'] == 'Attribute']
        if parts:
            for p in parts:
                out[p['data']['label']] = types       # a part of a composite key is part of the key
        else:
            out[a['data']['label']] = types
    return out


def card(details):
    return (details['minCardinality'], details['maxCardinality'])


def main():
    quiet = '--quiet' in sys.argv
    tables, _ = parse(SQL)
    by_id, kids, ents, rels = load_erd(ERD)
    problems = []
    used_rels = set()
    rows = ['| Table | Drawn as | Columns | Foreign keys |', '|---|---|---|---|']

    def ename(details):
        return by_id[details['id']]['data']['label']

    def rels_between(a, b):
        out = []
        for r in rels:
            s, t = ename(r['data']['sourceEntityDetails']), ename(r['data']['targetEntityDetails'])
            if {s, t} == {a, b} and (a != b or s == t):
                out.append(r)
        return out

    mn_tables = {n for n, t in tables.items() if n not in ents and n not in MULTIVALUED}
    for name, t in tables.items():
        fkcols = {c for f in t.fks for c in f['cols']}
        if name in MULTIVALUED:
            owner, attr = MULTIVALUED[name]
            mv = [a for a in kids.get(ents[owner]['id'], []) if owner in ents and a['data']['label'] == attr]
            ok = bool(mv) and bool((mv[0]['data'].get('types') or {}).get('Multivalued'))
            if not ok:
                problems.append('%s: no multivalued attribute %s on %s' % (name, attr, owner))
            rows.append('| `%s` | multivalued attribute `%s` of `%s` | %s | %s |' % (name, attr, owner, 'ok' if ok else 'MISSING', 'ok' if ok else '-'))
            continue
        if name in mn_tables:
            parents = sorted({f['parent'] for f in t.fks})
            cand = [r for r in rels if r['data']['label'] == name]
            if len(cand) != 1 or len(parents) != 2:
                problems.append('%s: expected one relationship named %s between %s' % (name, name, parents))
                rows.append('| `%s` | MISSING | - | - |' % name)
                continue
            r = cand[0]
            used_rels.add(r['id'])
            ends = sorted([ename(r['data']['sourceEntityDetails']), ename(r['data']['targetEntityDetails'])])
            if ends != parents:
                problems.append('%s: relationship joins %s, table joins %s' % (name, ends, parents))
            want = {c[0] for c in t.cols if c[0] not in fkcols}
            have = set(attrs_of(kids, r))
            if want != have:
                problems.append('%s: attributes %s, columns %s' % (name, sorted(have), sorted(want)))
            rows.append('| `%s` | M:N relationship `%s` | %s | %s |' % (name, name, 'ok' if want == have else 'DIFFERENT', 'ok' if ends == parents else 'DIFFERENT'))
            continue
        if name not in ents:
            problems.append('%s: not in the diagram' % name)
            rows.append('| `%s` | MISSING | - | - |' % name)
            continue
        e = ents[name]
        weak = e['data'].get('type') == 'Weak'
        have = attrs_of(kids, e)
        want = {c[0] for c in t.cols if c[0] not in fkcols}
        col_ok = set(have) == want
        if not col_ok:
            problems.append('%s: missing attributes %s, extra attributes %s' % (name, sorted(want - set(have)), sorted(set(have) - want)))
        for c in t.pk:
            if c in fkcols:
                continue
            types = have.get(c) or {}
            key = 'Partially Unique' if weak else 'Unique'
            if not types.get(key):
                problems.append('%s.%s: primary-key column is not drawn as a %s' % (name, c, 'partial key' if weak else 'key'))
        fk_ok = True
        for f in t.fks:
            cand = [r for r in rels_between(name, f['parent']) if r['id'] not in used_rels]
            if not cand:
                problems.append('%s: no relationship for %s (-> %s)' % (name, f['name'], f['parent']))
                fk_ok = False
                continue
            nullable = any(t.col(c)[2] for c in f['cols'])
            unique = any(set(u[1]) == set(f['cols']) and not u[2] for u in t.uniques)  # a filtered index is not 1:1 or set(t.pk) == set(f['cols'])
            identifying = weak and set(f['cols']) <= set(t.pk)
            want_parent = ('Optional' if nullable else 'Mandatory', 'One')

            def fits(r):
                s, d = r['data']['sourceEntityDetails'], r['data']['targetEntityDetails']
                if name == f['parent']:                       # recursive: source = the referenced side
                    pd, cd = s, d
                else:
                    pd, cd = (s, d) if ename(s) == f['parent'] else (d, s)
                return (card(pd) == want_parent and cd['maxCardinality'] == ('One' if unique else 'Many')
                        and bool(r['data'].get('isIdentifying')) == identifying)
            good = [r for r in cand if fits(r)]
            r = (good or cand)[0]
            used_rels.add(r['id'])
            if not good:
                fk_ok = False
                problems.append('%s: relationship %s for %s has the wrong cardinality or identifying flag '
                                '(expected %s at %s, %s at %s%s)' % (name, r['data']['label'], f['name'], want_parent, f['parent'],
                                                                     'One' if unique else 'Many', name, ', identifying' if identifying else ''))
        shape = 'weak entity' if weak else 'entity'
        rows.append('| `%s` | %s | %s | %s |' % (name, shape, 'ok' if col_ok else 'DIFFERENT', 'ok (%d)' % len(t.fks) if fk_ok else 'DIFFERENT'))
    for label in ents:
        if label not in tables:
            problems.append('entity %s is not a table' % label)
    for r in rels:
        if r['id'] not in used_rels:
            problems.append('relationship %s (%s - %s) matches no foreign key' % (
                r['data']['label'], ename(r['data']['sourceEntityDetails']), ename(r['data']['targetEntityDetails'])))
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(rows) + '\n')
    if not quiet:
        for p in problems:
            print('PROBLEM', p)
    print('tables %d, entities %d, relationships %d | problems: %d' % (len(tables), len(ents), len(rels), len(problems)))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
