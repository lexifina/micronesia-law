"""Add the six other amendments of 4 July 2023 (Fourth Constitutional Convention) to constitution/.

    python -X utf8 tools/constitution/append_convention_2022.py <download dir> [--check OCRDIR] [--commit]

Run in a clone whose main is at the commit before these (tools/constitution/append.py made the three before them).
Sources:
  - JOURNAL: Journal of the Fourth FSM Constitutional Convention, Volume I (compiled by the Office of the Convention
    Secretary), on the FSM Legal Information System. Its pages 632-663 (PDF pages 641-673) reproduce the eight
    proposals the Convention adopted, as signed by its President and attested by its Secretary. Those pages are
    scans; the wording below is read from them. --check OCRDIR compares it with a Tesseract (eng) reading of PDF
    pages 641-673 (files p641.txt ...), after removing the scans' line numbers, and prints "N/N match".
  - LIS9: the FSM Legal Information System page for Article IX, for section 6 as it read until 2023, which the 1991
    text in this repository lacked (it went from section 5 to section 7).

It makes, on top of main, with git plumbing (temporary index; the work tree is not used):
  1. a correction adding Article IX section 6 as in force from 1991 (author date 1991-07-02);
  2. one commit per Convention proposal, author the proposal, author date noon (Pohnpei, UTC+11) on 4 July 2023,
     the referendum day (the President's proclamation of 4 October 2023 declares all nine amendments effective
     as of the date of the election): 4-13 CCD1 (IX 2(m)), 4-03 (IX 2(q)), 4-06 CCD2 (IX 6), 4-11 CCD2 (IX 9),
     4-07 CCD2 (XI 6), 4-09 CCD1 (XII new section 4);
  3. constitution/README.md updated, and this script.
Committer Lexifina, committer date now and never before main's. It does not push. Stdlib only.
"""
import hashlib
import os
import re
import subprocess
import sys
import time
import urllib.request

JOURNAL = 'https://www.fsmlaw.org/fsm/constitution/Journal/Volume1.pdf'
JOURNAL_SHA = '0535cc8d1c113c04621ccd9a4078467938a4cfa4d4a19715e7184b93936d797d'
LIS9 = 'https://www.fsmlaw.org/fsm/constitution/article9.htm'
PROCLAMATION = ('https://gov.fm/president-simina-issues-presidential-proclamation-for-the-amendments-to-the-'
                'constitution-of-the-federated-states-of-micronesia/')
SLUG = 'micronesia'

IX6_1991 = ('Section 6. Net revenue derived from ocean floor mineral resources exploited under Section 2(m) shall be '
            'divided equally between the national government and the appropriate state government.\n')

IX2M = ('(m) to regulate the ownership, exploration, and exploitation of natural resources within the marine space of '
        'the Federated States of Micronesia beyond 12 miles from island baselines; provided that\n\n'
        '(i) not less than fifty percent (50%) of all revenue collected from all forms of fishing fees are shared with '
        'the State governments;\n\n'
        '(ii) seventy percent (70%) of the revenue shared with the State governments pursuant to paragraph (i) shall be '
        'shared among the State governments based on population as determined by the most recent census, and thirty '
        'percent (30%) of the revenue shared with the State governments pursuant to paragraph (i) shall be shared '
        'equally among the State governments; and\n\n'
        '(iii) all funds shared pursuant to paragraphs (i) and (ii) shall be paid into the State treasuries;')
IX2Q = ('(q) to override a Presidential veto by not less than a 2/3 vote of all the members elected from congressional '
        'districts in each state followed by a 3/4 vote of all the members elected at large; and')
IX6 = ('Section 6. Net revenue derived from seabed and subsoil minerals and other non-living resources exploited from '
       'the jurisdiction of the Federated States of Micronesia beyond 12 miles from island baselines shall be divided '
       'equally between the national government and the appropriate state government or state governments. Where two '
       'or more state governments are entitled to such net revenue, such state governments shall be entitled to fifty '
       'percent (50%), divided equally among them. Congress shall give effect to this provision by statute in a manner '
       'consistent with international treaty obligations of the Federated States of Micronesia.\n')
IX9 = ('Section 9. A person is ineligible to be a member of Congress unless he is at least 30 years of age on the day of '
       'election, a citizen of the Federated States of Micronesia by birth, a domiciliary of the State from which he is '
       'elected, and has been residing in the Federated States of Micronesia for at least 5 years. A person convicted '
       'of a felony by a state or national government court is ineligible to be a member of Congress. The Congress may '
       'modify this provision or prescribe additional qualifications; knowledge of English language may not be a '
       'qualification.\n')
XI6 = ('Section 6.\n\n'
       '(a) The trial division of the Supreme Court has original and exclusive jurisdiction in cases affecting officials '
       'of foreign governments, disputes between states, admiralty or maritime cases, and in cases in which the national '
       'government is a party except where an interest in land is at issue.\n\n'
       '(b) The national courts, including the trial division of the Supreme Court, have concurrent original '
       'jurisdiction in cases arising under this Constitution; national law or treaties; and in disputes between a '
       'state and a citizen of another state, between citizens of different states, between a state or a citizen '
       'thereof, and a foreign state, citizen, or subject; except that the competent state courts shall have exclusive '
       'jurisdiction in cases where an interest in land is at issue.\n\n'
       '(c) When jurisdiction is concurrent, the proper court may be prescribed by statute.\n')
XII4 = ('Section 4.\n\n'
        '(a) The Office of the Independent Prosecutor is hereby established.\n\n'
        '(b) The President shall appoint an Independent Prosecutor, with the advice and consent of 2/3 of the members of '
        'Congress, to serve for a term of six (6) years and until a successor is appointed and confirmed. The '
        'Independent Prosecutor shall not be reappointed to a consecutive term. The President shall appoint the first '
        'Independent Prosecutor within one hundred eighty (180) days of the effective date of this section.\n\n'
        '(c) If the President does not appoint the Independent Prosecutor within the one hundred eighty (180) days, the '
        'Chief Justice shall immediately appoint an acting Independent Prosecutor to serve until a successor is '
        'appointed by the President with the advice and consent of Congress.\n\n'
        '(d) The Independent Prosecutor has the exclusive authority to:\n\n'
        '(i) investigate and prosecute any person or entity, whether private or public, or any official of the '
        'national, state, or local government for the commission of any national offense relating to national funds;'
        '\n\n'
        '(ii) investigate and prosecute any official of the national government for the commission of any national '
        'offense involving public corruption; and\n\n'
        '(iii) investigate and prosecute any person for any offense of obstruction or perjury committed in connection '
        'with an investigation or prosecution by the Independent Prosecutor.\n\n'
        'In the event of a conflict of interest inhibiting the investigation or prosecutorial capability of the '
        'Independent Prosecutor or the office, the Chief Justice shall appoint special counsel to investigate and '
        'prosecute the specific cases that are affected by such conflict of interest.\n\n'
        '(e) The Independent Prosecutor may compel witness testimony and production of documents by subpoena, effect '
        'lawful search and seizure, and exercise such other powers as may be necessary to the investigation or '
        'prosecution. The powers and qualifications of the Independent Prosecutor may be prescribed by statute.\n\n'
        '(f) The Office of the Independent Prosecutor shall be independent of administrative control. The Office shall '
        'be adequately funded by Congress. No statute, regulation, or directive shall be enacted or enforced which has '
        'the effect of reducing or eliminating the independence, power, or capability of that Office. The compensation '
        'of the Independent Prosecutor and staff shall not be reduced during the term in office. The Independent '
        'Prosecutor shall report at least once a year to the President and Congress.\n\n'
        '(g) The Independent Prosecutor may be removed from office for good cause by the President with a 2/3 vote of '
        'the members of Congress. Upon removal of the Independent Prosecutor or vacancy in the position, the Chief '
        'Justice shall immediately appoint an acting Independent Prosecutor to serve until a successor is appointed by '
        'the President with the advice and consent of 2/3 of the members of Congress.\n')

# (proposal, adopted, subject, path, how) in commit order
PROPOSALS = [
    ('4-13, CCD1', '2022-06-27', 'Article IX section 2(m): revenue from fishing fees shared with the States',
     'constitution/article-09/section-02.md', ('sub', 'm', IX2M), 'pages 637-639'),
    ('4-03', '2022-06-23', 'Article IX section 2(q): votes required to override a Presidential veto',
     'constitution/article-09/section-02.md', ('sub', 'q', IX2Q), 'pages 641-642'),
    ('4-06, CCD2', '2022-06-23', 'Article IX section 6: net revenue from seabed and subsoil resources',
     'constitution/article-09/section-06.md', ('file', IX6), 'pages 644-646'),
    ('4-11, CCD2', '2022-06-27', 'Article IX section 9: eligibility to be a member of Congress',
     'constitution/article-09/section-09.md', ('file', IX9), 'pages 648-650'),
    ('4-07, CCD2', '2022-06-13', 'Article XI section 6: competent state courts have exclusive jurisdiction where an '
     'interest in land is at issue', 'constitution/article-11/section-06.md', ('file', XI6), 'pages 652-654'),
    ('4-09, CCD1', '2022-06-23', 'Article XII new section 4: Office of the Independent Prosecutor',
     'constitution/article-12/section-04.md', ('file', XII4), 'pages 656-660'),
]

MSG = """Constitution, {subject} (Committee Proposal No. {prop}), in force 2023-07-04

Proposed by the Fourth Constitutional Convention (Committee Proposal No. {prop}, adopted {adopted})
and approved at the referendum of 4 July 2023. Wording as adopted, signed by the Convention's
President and attested by its Secretary, reproduced in the Journal of the Fourth FSM Constitutional
Convention, Volume I, {pages}; read from the scan.

Kind: constitution
In-force: 2023-07-04
In-force-basis: Presidential proclamation of 2023-10-04: amendments effective as of the date of the referendum (2023-07-04)
In-force-source: {procl}
Amended-by: Committee Proposal No. {prop}, Fourth FSM Constitutional Convention
Text-source: Journal of the Fourth FSM Constitutional Convention, Volume I (scan), FSM Legal Information System
Source: {src}
Source-sha256: {sha}
"""

CORRECTION = """Correction: Constitution, Article IX section 6 added (text in force from 1991)

The 1991 text read from the FSM Legal Information System (commit e6854f0) left out Article IX
section 6 (net revenue from ocean floor mineral resources). It is added as that page gives it;
no other change.

Kind: correction
In-force: 1991-07-02
Corrects: constitution 1991-07-02..
Reason: section missing from the text as first read
Act-path: constitution
Files: constitution/article-09/section-06.md
Source: {src}
"""

README_OLD = re.compile(r'- Not yet applied: the other six 2023 amendments.*?official copy\.\n', re.S)
README_NEW = """- Article IX sections 2(m), 2(q), 6 and 9, Article XI section 6 and Article XII section 4: Committee Proposals
  4-13 CCD1, 4-03, 4-06 CCD2, 4-11 CCD2, 4-07 CCD2 and 4-09 CCD1 as adopted, reproduced (scans) in the Journal of the
  Fourth FSM Constitutional Convention, Volume I, pages 632-663 ({src}), sha256 {sha}.
- Article IX section 6 as in force from 1991 was missing from the text first read; it is added from {lis}.
"""


def sub_para(text, letter, new):
    paras = text.rstrip('\n').split('\n\n')
    out, skip = [], False
    for p in paras:
        if re.match(r'\(%s\) ' % letter, p):
            out.append(new)
            skip = True
            continue
        if skip and re.match(r'\((i|ii|iii|iv)\) ', p):
            continue
        skip = False
        out.append(p)
    assert sum(1 for p in out if p == new) == 1, letter
    return '\n\n'.join(out) + '\n'


def norm(s):
    s = s.replace('’', "'").replace('‘', "'")
    return re.sub(r'\s+', ' ', s).strip()


def check(ocrdir):
    pages = []
    for f in sorted(os.listdir(ocrdir)):
        if f.endswith('.txt'):
            t = open(os.path.join(ocrdir, f), encoding='utf-8').read()
            t = re.sub(r'(?m)^\s*\d{1,2}\.?\s+', '', t)          # line numbers of the scans
            t = re.sub(r'(?m)^\s*\d{1,2}\s*$', '', t)
            t = re.sub(r'(?m)^(Fourth Constitutional Convention.*|Federated States of Micronesia\s*|'
                       r'January-March.*|-\d+-|me|ee|tos|a ee enter.*|pte ee.*)$', '', t)
            t = re.sub(r'(?m)^(?!and\s*$)(?:[a-zA-Z]{1,3}\W*\s+)*[a-zA-Z]{1,3}\W*$', '', t)   # scan noise: short tokens only
            pages.append(t)
    raw = norm('\n'.join(pages))
    for a, b in [('(1) not less', '(i) not less'), ('(£)', '(f)'), ('eftect.', 'effect'),
                 ('authority (i) (ii) (iii) investigate and prosecute any person or entity',
                  'authority to: (i) investigate and prosecute any person or entity'),
                 ('relating to national funds; investigate', 'relating to national funds; (ii) investigate'),
                 ('corruption; and investigate', 'corruption; and (iii) investigate'),
                 ('Section 2. The following powers are expressly delegated to Congress: ', '')]:
        raw = raw.replace(a, b)
    ok = n = 0
    for _, _, _, path, how, _ in PROPOSALS:
        body = how[2] if how[0] == 'sub' else how[1]
        for para in body.strip().split('\n\n'):
            n += 1
            if norm(para) in raw:
                ok += 1
            else:
                print('MISMATCH', path, norm(para)[:90])
    print('%d/%d match' % (ok, n))


def git(*args, inp=None, env=None):
    r = subprocess.run(['git', *args], input=inp, capture_output=True, env=env, check=True)
    return r.stdout.decode('utf-8')


def main():
    d = sys.argv[1]
    src = os.path.join(d, 'fsmcc4-journal-volume1.pdf')
    if not os.path.exists(src):
        urllib.request.urlretrieve(JOURNAL, src)
    sha = hashlib.sha256(open(src, 'rb').read()).hexdigest()
    print('journal sha256', 'ok' if sha == JOURNAL_SHA else 'DIFFERS ' + sha)
    if sha != JOURNAL_SHA:
        sys.exit(1)
    lis = urllib.request.urlopen(LIS9, timeout=60).read().decode('utf-8', 'replace')
    lis_t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', lis).replace('&nbsp;', ' '))
    assert norm(IX6_1991) in norm(lis_t), 'IX s6 (1991) not found on the LIS page'
    if '--check' in sys.argv:
        check(sys.argv[sys.argv.index('--check') + 1])
    if '--commit' not in sys.argv:
        return
    head = git('rev-parse', 'refs/heads/main').strip()
    floor = int(git('log', '-1', '--format=%ct', head))
    index = os.path.join(git('rev-parse', '--absolute-git-dir').strip(), 'fsmcc4.index')
    env = dict(os.environ, GIT_INDEX_FILE=index)
    n = [0]

    def commit(files, msg, author, email, adate):
        git('read-tree', head, env=env)
        for p, data in files.items():
            blob = git('hash-object', '-w', '--stdin', inp=data.encode('utf-8')).strip()
            git('update-index', '--add', '--cacheinfo', '100644,%s,%s' % (blob, p), env=env)
        stamp = max(int(time.time()), floor + 1) + n[0]
        n[0] += 1
        cenv = dict(os.environ, GIT_AUTHOR_NAME=author, GIT_AUTHOR_EMAIL=email,
                    GIT_AUTHOR_DATE=adate or '%d +0000' % stamp, GIT_COMMITTER_NAME='Lexifina',
                    GIT_COMMITTER_EMAIL='%s-law@lexifina.com' % SLUG, GIT_COMMITTER_DATE='%d +0000' % stamp)
        return git('commit-tree', git('write-tree', env=env).strip(), '-p', head, '-m', msg, env=cenv).strip()

    def show(p):
        return git('show', '%s:%s' % (head, p))

    head = commit({'constitution/article-09/section-06.md': IX6_1991}, CORRECTION.format(src=LIS9),
                  'Constitution of the Federated States of Micronesia', 'constitution@fsmlaw.org.invalid',
                  '1991-07-02 12:00:00 +1100')
    for k, (prop, adopted, subject, path, how, pages) in enumerate(PROPOSALS):
        text = sub_para(show(path), how[1], how[2]) if how[0] == 'sub' else how[1]
        num = prop.split(',')[0]
        head = commit({path: text}, MSG.format(subject=subject, prop=prop, adopted=adopted, pages=pages,
                                               procl=PROCLAMATION, src=JOURNAL, sha=sha),
                      'Committee Proposal No. %s' % prop, 'committee-proposal-%s@constitution.gov.fm.invalid' % num,
                      '2023-07-04 12:00:%02d +1100' % (k + 3))
        print(prop, head)
    readme = show('constitution/README.md')
    readme = readme.replace('and by the nine amendments approved at the referendum of\n4 July 2023, of which three are '
                            'applied here.', 'and by the nine amendments approved at the referendum of\n4 July 2023.')
    readme = README_OLD.sub(README_NEW.format(src=JOURNAL, sha=sha, lis=LIS9), readme)
    readme = readme.replace('`tools/constitution/append.py` recreates these commits.',
                            '`tools/constitution/append.py` and `tools/constitution/append_convention_2022.py` '
                            'recreate these commits.')
    tool = open(os.path.abspath(__file__), encoding='utf-8').read().replace('\r\n', '\n')
    head = commit({'constitution/README.md': readme, 'tools/constitution/append_convention_2022.py': tool},
                  'Constitution: README and the tool for the six other amendments of 4 July 2023\n\n'
                  'tools/constitution/append_convention_2022.py downloads the Convention journal, checks its\n'
                  'sha256 and recreates the commits before this one.\n\nKind: documentation\n',
                  'Lexifina', '%s-law@lexifina.com' % SLUG, None)
    os.remove(index)
    git('update-ref', 'refs/heads/main', head)
    print('main', head)


if __name__ == '__main__':
    main()
