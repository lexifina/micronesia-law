"""Recreate the commits that bring constitution/ up to the text in force since 4 July 2023.

Run from anywhere, with the repo checked out at the commit before them (constitution/ and tools/constitution/
in the work tree):

    python tools/constitution/append.py <repo>            # writes the files and makes the commits
    python tools/constitution/append.py <repo> --check    # only downloads the sources and checks their sha256

It makes, in order:
  1. a correction: Article XIII section 7 loses a stray mis-decoded character read from the FSM Legal
     Information System page (commit e6854f0);
  2. Committee Proposal No. 4-04 of the Fourth Constitutional Convention: Article XIV section 1 (2/3 of the votes);
  3. Committee Proposal No. 4-05: Article III (citizenship) as it now reads, five sections;
  4. the amendment proposed by Public Law No. 22-172 (C.B. No. 22-255): Article XIII section 8 (healthy
     environment), with constitution/README.md and this script.

All three amendments were approved at the referendum of 4 July 2023; the President's proclamation of 4 October 2023
declares them effective as of the date of the election. The two Convention proposals are scanned certified copies
(no text layer): their wording below is read from the scans, word for word. The Public Law's wording is checked
against its PDF text layer by --check. Stdlib only.
"""
import hashlib, os, re, shutil, subprocess, sys, urllib.request
from datetime import datetime, timezone

CP404 = 'http://web.archive.org/web/20240511213742id_/https://constitution.gov.fm/wp-content/uploads/2022/06/Threshold-Proposal4640-1.pdf'
CP405 = 'http://web.archive.org/web/20250515180635id_/https://constitution.gov.fm/wp-content/uploads/2022/06/Dual-Citizenship-Proposal4639.pdf'
PL = 'https://cfsm.gov.fm/wp-content/uploads/2024/07/PUBLIC_LAW_NO__22-172.pdf'
LIS13 = 'http://www.fsmlaw.org/fsm/constitution/article13.htm'
PROCLAMATION = ('https://gov.fm/president-simina-issues-presidential-proclamation-for-the-amendments-to-the-'
                'constitution-of-the-federated-states-of-micronesia/')
SHA = {CP404: '0d77c7c47a1e2119f0c72853e6fb52f92f7430fbdedd39e32c16cded403bd9ee',
       CP405: '068854d3ddb8eb19ae9361448c9b92d6d2caab09e7b8d188dc0bd8667fd7265d',
       PL: '49f98471fe53cdb171413b9a32ed980ecc065632ee09428f7259608804b9ce78'}
SUPERSEDED = 'e6854f0df48020fcc050fa2427c6d05c66a5e913'

S7 = ('Section 7. On assuming office, all public officials shall take an oath to uphold, promote, and support the laws '
      'and the Constitution as prescribed by statute.\n')
XIV1 = ('Section 1. An amendment to this Constitution may be proposed by a constitutional convention, popular '
        'initiative, or Congress in a manner provided by law. A proposed amendment shall become a part of the '
        'Constitution when approved by 2/3 of the votes cast on that amendment in each of 3/4 of the states. If '
        'conflicting constitutional amendments submitted to the voters at the same election are approved, the '
        'amendment receiving the highest number affirmative votes shall prevail to the extent of such conflict.\n')
III = {
    'section-01.md': 'Section 1. A person who is a citizen of the Trust Territory immediately prior to the effective date '
                     'of this Constitution and a domiciliary of a District ratifying this Constitution is a citizen and '
                     'national of the Federated States of Micronesia.\n',
    'section-02.md': 'Section 2. A person born of parents one or both of whom are citizens of the Federated States of '
                     'Micronesia is a citizen and national of the Federated States by birth.\n',
    'section-03.md': 'Section 3. Citizenship of another country shall not affect a person’s Federated States of '
                     'Micronesia citizenship, as provided under Section 2.\n',
    'section-04.md': 'Section 4. A person who has knowingly renounced his citizenship of the Federated States of '
                     'Micronesia shall remain a national of the Federated States of Micronesia, except as may be '
                     'provided by law. A national of the Federated States of Micronesia may regain his citizenship of '
                     'the Federated States of Micronesia in accordance with the residency requirement and other '
                     'conditions as may be prescribed by law.\n',
    'section-05.md': 'Section 5. This Article shall be applied retroactively.\n',
}
XIII8 = ('Section 8. The national government of the Federated States of Micronesia recognizes the right of the people '
         'to a healthy environment and shall take steps reasonable and necessary to respect, protect, and promote '
         'this right.\n')

README = f"""# Constitution of the Federated States of Micronesia

The Constitution (in force 10 May 1979) as amended in 1991 and by the nine amendments approved at the referendum of
4 July 2023, of which three are applied here. One file per section, per article a `heading.md`.

- Text to 1991: FSM Legal Information System (fsmlaw.org), unofficial copy of the official text.
- Article XIV section 1: Committee Proposal No. 4-04, Fourth Constitutional Convention, certified copy
  ({CP404.replace('id_/', '/')}), sha256 {SHA[CP404]}.
- Article III: Committee Proposal No. 4-05, certified copy ({CP405.replace('id_/', '/')}),
  sha256 {SHA[CP405]}.
- Article XIII section 8: Public Law No. 22-172 (C.B. No. 22-255), Congress of the FSM ({PL}), sha256 {SHA[PL]}.
- In force: as of 4 July 2023, by the President's proclamation of 4 October 2023 ({PROCLAMATION}).
- Not yet applied: the other six 2023 amendments, proposed by the Convention (Article IX sections 2(m), 2(q), 6 and 9,
  Article XI section 6, Article XII new section 4: Committee Proposals 4-03, 4-06 CCD2, 4-13 CCD1 and others); their
  adopted wording was not found in an official copy.

Retrieved 10 December 2026. `tools/constitution/append.py` recreates these commits.
"""

PROC = 'Presidential proclamation of 2023-10-04: amendments effective as of the date of the referendum (2023-07-04)'
STEPS = [
    dict(author=('Constitution of the Federated States of Micronesia', 'constitution@fsmlaw.org.invalid'),
         date='1991-07-02T12:00:00+11:00',
         write={'constitution/article-13/section-07.md': S7},
         msg='Correction: Constitution, Article XIII section 7: stray character removed\n\n'
             'The text read from the FSM Legal Information System page for Article XIII (commit e6854f0) ended\n'
             'section 7 with a mis-decoded character. It is removed; no other change.\n',
         trailers=[('Kind', 'correction'), ('In-force', '1991-07-02'), ('Corrects', 'constitution 1991-07-02..'),
                   ('Supersedes', SUPERSEDED), ('Reason', 'stray mis-decoded character after the section text'),
                   ('Act-path', 'constitution'), ('Files', 'constitution/article-13/section-07.md'),
                   ('Source', LIS13)]),
    dict(author=('Committee Proposal No. 4-04', 'committee-proposal-4-04@constitution.gov.fm.invalid'),
         date='2023-07-04T12:00:00+11:00',
         write={'constitution/article-14/section-01.md': XIV1},
         msg='Constitution, Article XIV section 1: amendments need 2/3 of the votes in each of 3/4 of the states '
             '(Committee Proposal No. 4-04), in force 2023-07-04\n\n'
             'Proposed by the Fourth Constitutional Convention (Committee Proposal No. 4-04, adopted 12 March 2020)\n'
             'and approved at the referendum of 4 July 2023. The wording is the Convention\'s certified copy, word\n'
             'for word (it reads "the highest number affirmative votes"), read from its scan.\n',
         trailers=[('Kind', 'constitution'), ('In-force', '2023-07-04'), ('In-force-basis', PROC),
                   ('In-force-source', PROCLAMATION),
                   ('Amended-by', 'Committee Proposal No. 4-04, Fourth FSM Constitutional Convention'),
                   ('Text-source', 'scanned certified copy published by the FSM Constitutional Convention (archived)'),
                   ('Source', CP404.replace('id_/', '/')), ('Source-sha256', SHA[CP404])]),
    dict(author=('Committee Proposal No. 4-05', 'committee-proposal-4-05@constitution.gov.fm.invalid'),
         date='2023-07-04T12:00:01+11:00',
         write={f'constitution/article-03/{k}': v for k, v in III.items()},
         delete=['constitution/article-03/section-06.md'],
         msg='Constitution, Article III: dual citizenship (Committee Proposal No. 4-05), in force 2023-07-04\n\n'
             'Proposed by the Fourth Constitutional Convention (Committee Proposal No. 4-05, adopted 13 March 2020)\n'
             'and approved at the referendum of 4 July 2023. Article III now reads as the proposal sets it out:\n'
             'five sections (sections 1 and 2 unchanged; former sections 3 to 6 replaced). Wording from the\n'
             'Convention\'s certified copy, read from its scan.\n',
         trailers=[('Kind', 'constitution'), ('In-force', '2023-07-04'), ('In-force-basis', PROC),
                   ('In-force-source', PROCLAMATION),
                   ('Amended-by', 'Committee Proposal No. 4-05, Fourth FSM Constitutional Convention'),
                   ('Text-source', 'scanned certified copy published by the FSM Constitutional Convention (archived)'),
                   ('Source', CP405.replace('id_/', '/')), ('Source-sha256', SHA[CP405])]),
    dict(author=('Public Law No. 22-172', 'pl-22-172@cfsm.gov.fm.invalid'),
         date='2023-07-04T12:00:02+11:00',
         write={'constitution/article-13/section-08.md': XIII8, 'constitution/README.md': README},
         copy_self=True,
         msg='Constitution, Article XIII section 8: right to a healthy environment (Public Law No. 22-172), '
             'in force 2023-07-04\n\n'
             'Proposed by the Congress of the FSM (C.B. No. 22-255, approved by the President on 4 January 2023;\n'
             'the enrolled copy\'s header prints P.C. No. 22-384) and approved at the referendum of 4 July 2023.\n'
             'Wording from the Act\'s text layer. Adds constitution/README.md and tools/constitution/append.py.\n'
             'Open: the other six 2023 amendments (Article IX sections 2(m), 2(q), 6, 9; Article XI section 6;\n'
             'Article XII section 4), whose adopted wording was not found in an official copy.\n',
         trailers=[('Kind', 'constitution'), ('In-force', '2023-07-04'), ('In-force-basis', PROC),
                   ('In-force-source', PROCLAMATION), ('Amended-by', 'Public Law No. 22-172 (C.B. No. 22-255)'),
                   ('Text-source', 'PDF text layer published by the Congress of the FSM'),
                   ('Source', PL), ('Source-sha256', SHA[PL])]),
]


def check():
    ok = True
    for url, want in SHA.items():
        data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}),
                                      timeout=120).read()
        got = hashlib.sha256(data).hexdigest()
        print(('ok  ' if got == want else 'DIFF') + ' ' + url)
        ok &= got == want
    return ok


def run(repo):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    for i, s in enumerate(STEPS):
        for p, text in s.get('write', {}).items():
            os.makedirs(os.path.dirname(os.path.join(repo, p)), exist_ok=True)
            with open(os.path.join(repo, p), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
        for p in s.get('delete', []):
            subprocess.run(['git', '-C', repo, 'rm', '-q', p], check=True)
        if s.get('copy_self'):
            dst = os.path.join(repo, 'tools', 'constitution', 'append.py')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.abspath(__file__) != os.path.abspath(dst):
                shutil.copyfile(__file__, dst)
        paths = [p for p in ('constitution', 'tools/constitution') if os.path.isdir(os.path.join(repo, p))]
        subprocess.run(['git', '-C', repo, 'add', '-A', '--', *paths], check=True)
        msg = s['msg'] + '\n' + '\n'.join(f'{k}: {v}' for k, v in s['trailers']) + '\n'
        env = dict(os.environ, GIT_AUTHOR_NAME=s['author'][0], GIT_AUTHOR_EMAIL=s['author'][1],
                   GIT_AUTHOR_DATE=s['date'], GIT_COMMITTER_NAME='Lexifina',
                   GIT_COMMITTER_EMAIL='micronesia-law@lexifina.com',
                   GIT_COMMITTER_DATE=now.isoformat())
        subprocess.run(['git', '-C', repo, '-c', 'user.name=Lexifina', '-c', 'user.email=micronesia-law@lexifina.com',
                        'commit', '-q', '--cleanup=verbatim', '-F', '-'], input=msg.encode(), env=env, check=True)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if '--check' in sys.argv:
        sys.exit(0 if check() else 1)
    run(sys.argv[1])
