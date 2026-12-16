# Git and SSH identities. Host profiles, per-directory git includes and the
# host-boundaries check all read from here, so an address only lives in one place.
{
  personal = {
    name = "nunocf";
    email = "nunogcferreira@gmail.com";
    githubUser = "nunocf";
    sshKey = "~/.ssh/id_ed25519";
  };

  work = {
    name = "Nuno Ferreira";
    email = "nuno@rivero.tech";
    githubUser = null;
    sshKey = "~/.ssh/id_ed25519_rivero";
  };
}
