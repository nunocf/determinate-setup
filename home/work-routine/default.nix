# The work routine's scheduled half: the morning brief and the evening wrap, on weekdays, as launchd agents.
# Both are plain scripts (scripts/) run inside the notebook's devenv shell, where work-pull, work-parity, zk and glab
# live. No model is called: the judgment calls stay for a session.
# launchd uses the Mac's local time, so the times follow me between Lisbon and Zurich.
{
  config,
  pkgs,
  ...
}: let
  ids = import ../../lib/identities.nix;
  notebook = "${config.home.homeDirectory}/dev/myzk";
  logs = "${config.home.homeDirectory}/Library/Logs";

  command = name: script:
    pkgs.writeShellApplication {
      inherit name;
      text = ''
        cd ${notebook}
        exec devenv shell -- ${pkgs.python3}/bin/python3 ${./scripts}/${script} "$@"
      '';
    };
  brief = command "day-brief" "brief.py";
  wrap = command "day-wrap" "wrap.py";
  # Plain file work on the notebook: no devenv shell needed.
  direct = name: script:
    pkgs.writeShellApplication {
      inherit name;
      text = ''exec ${pkgs.python3}/bin/python3 ${./scripts}/${script} "$@"'';
    };
  review = direct "work-review" "review.py";
  index = direct "work-index" "index.py";

  weekdays = hour: minute:
    map (day: {
      Weekday = day;
      Hour = hour;
      Minute = minute;
    }) [1 2 3 4 5];

  agent = pkg: when: {
    enable = true;
    config = {
      ProgramArguments = ["${pkg}/bin/${pkg.name}"];
      StartCalendarInterval = when;
      StandardOutPath = "${logs}/${pkg.name}.log";
      StandardErrorPath = "${logs}/${pkg.name}.log";
      ProcessType = "Background";
      EnvironmentVariables = {
        # launchd starts with a bare PATH: devenv and nix come from the profiles.
        PATH = "/etc/profiles/per-user/${config.home.username}/bin:/run/current-system/sw/bin:/nix/var/nix/profiles/default/bin:/usr/bin:/bin:/usr/sbin";
        # Granola: only meetings I recorded become checklists.
        WORK_EMAIL = ids.work.email;
      };
    };
  };
in {
  # Also runnable by hand: `day-brief`, `day-wrap`; `work-review FROM TO` for a range; `work-index` for
  # docs/start-here.md (the wrap refreshes it too).
  home.packages = [brief wrap review index];

  launchd.agents = {
    # Ready before 8:00 in Lisbon and well before 9:00 in Zurich.
    day-brief = agent brief (weekdays 7 45);
    day-wrap = agent wrap (weekdays 17 0);
  };
}
