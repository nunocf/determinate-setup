# The work routine's scripts against the fixture notebook in home/work-routine/tests (no notebook, no network).
{pkgs}:
pkgs.runCommand "work-routine" {nativeBuildInputs = [pkgs.python3];} ''
  cp -r ${../home/work-routine} work-routine
  chmod -R u+w work-routine
  cd work-routine/tests
  HOME=$TMPDIR python3 -m unittest -q
  touch "$out"
''
