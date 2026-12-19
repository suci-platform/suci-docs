<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Sūci. Proprietary: see LICENSE. -->
# Sūci and Microsoft Entra ID

**How people sign in to Sūci with their bank's Microsoft Entra ID, what Sūci checks, how Entra identities become Library Cards, and how
to set it up.** It applies equally to Okta, Ping and any other OpenID Connect provider; Entra ID is the one most banks use, so it is the
example throughout.

| | |
|---|---|
| Feature | F-SEC-01 (Entra ID / OIDC, MFA, group claims → Library Card principals), F-RBAC-06 (identity sync, first part) |
| Delivered | Release 1, Sprint 2 (suci-server `d9717eb`, suci-ui `3724be1`) |
| Configuration reference | `suci-server/docs/CONFIGURATION.md`, "Sign-in with Microsoft Entra ID" |
| Status | Built and tested against a test provider that really signs tokens; **not yet run against a live Entra tenant** |

---

## 1. In one paragraph

Entra ID says **who** a person is; Sūci decides **what** they may see. When someone signs in, the console sends them to Entra ID, Entra
signs them in (with multi-factor sign-in and the bank's Conditional Access policies), and sends them back with a one-time code. The
console hands that code to **Sūci Server**, which exchanges it with Entra itself, checks the signed ID token in every way that matters,
finds the person by their Entra object id, brings their group memberships in step with their Entra groups, and opens a Sūci session.
The console never sees a token and never decides anything. Roles stay in Sūci, granted at nodes of the Library, dated, with four eyes.

## 2. The sign-in, step by step

![Sign-in with Microsoft Entra ID](images/17-entra-sequence.svg)

| Step | What happens | Why it is done this way |
|---|---|---|
| 1–2 | The person presses **Sign in with Microsoft Entra ID**; the console asks the server to start a sign-in | The console is thin (the Drishti design): it holds no secrets for the provider |
| 3 | The server makes a random **state**, a **nonce** and a **PKCE verifier**, and keeps them in the Card Catalog (`oidc_logins`) for ten minutes | Kept in the database, not in one server's memory, so **any node of the cluster can finish what another began** |
| 4–5 | The console redirects the browser to Entra and sets a short, signed cookie holding the state | The cookie ties this sign-in to **this browser** |
| 6 | Entra signs the person in: password, **MFA**, Conditional Access | Entra stays the bank's single place for credentials and policy |
| 7–8 | Entra sends the browser back with a code; the console checks the cookie matches the state | A link carrying someone else's code cannot sign a person in (**login CSRF**) |
| 9–10 | The console passes state and code to the server, which takes the state **and deletes it at once** | A callback can never be replayed |
| 11 | The server exchanges the code with Entra, presenting the **PKCE verifier** (and the client secret) | A stolen code is useless without the verifier, which never left the server |
| 12 | The server checks the ID token (section 3) | Nothing from the browser is trusted |
| 13 | The server finds the person by `oid` and updates their claim-given group memberships (section 4) | Entra is the source of who belongs to which group |
| 14–16 | The server returns the person; the console opens a Sūci session and returns them where they were going | Sign-out and session checks then work exactly as for any Sūci session, on every console |

## 3. What Sūci Server checks

![Every check, and the attack it stops](images/19-entra-checks.svg)

The ID token is verified by Sūci Server with the Java platform's own cryptography: no JWT library, so nothing to misconfigure.

- **Signature:** RS256, RS384 or RS512, with a key Entra publishes at its `jwks_uri`. Other algorithms (`none`, `HS256`) are refused
  outright. When a token names a key id Sūci has not seen (Entra rotates its keys), the key set is fetched again, **at most once a
  minute**, so a forged key id cannot make Sūci hammer the provider.
- **Issuer:** exactly the configured tenant (`https://login.microsoftonline.com/<tenant id>/v2.0`), and the discovery document must
  name the same issuer.
- **Audience:** this application's client id; when a token names several audiences, `azp` must be this application.
- **Time:** not expired and not dated in the future (60 seconds of clock skew allowed).
- **Nonce:** the one made for this sign-in.
- **Multi-factor:** the token's `amr` claim must include `mfa`. Development may turn this off (`require-mfa=false`); **the production
  profile refuses to start** with it off, or with an issuer that is not HTTPS.
- **Who:** the `oid` must belong to a known, active Sūci person. A stranger is refused, and told the id an administrator needs.
- **Where to go next:** only a path on the console, never another site.

Every sign-in, allowed or refused, is written to the audit log.

## 4. From an Entra identity to a Library Card

![From an Entra identity to a Library Card](images/18-entra-mapping.svg)

**People.** A Sūci person is matched by `principals.external_id` = the Entra **object id** (`oid`), which never changes, unlike a name
or an email address. Two choices:

- **Known people only** (the default, `create-unknown=false`): someone in the tenant but not yet in Sūci is refused. An administrator
  adds them (or SCIM does, from Release 2) and grants their roles. Recommended for banks: access is always a decision.
- **Create on first sign-in** (`create-unknown=true`): a new account is made from `preferred_username` and `name`, **with no role and no
  group**. They can sign in, and see nothing until someone grants them a role.

**Groups.** Each Sūci group that mirrors an Entra security group carries that group's object id as its `external_id`. At every sign-in,
the person's **claim-given** memberships are made to match the `groups` claim: new groups joined, groups no longer named left. Both are
kept in history, so the Time Machine can say who was in which group on any date. Group ids Sūci does not know are ignored. Memberships
made by hand in Sūci, or by SCIM, are never touched by the claim.

**Roles** are never taken from Entra. They are granted in Sūci to people or groups, at a node (reader, writer, curator, admin) or for the
platform, with four eyes for anyone asking for a role for themselves. Granting a role to a group once means joiners and movers get the
right access at their next sign-in.

## 5. Setting up Entra ID

1. **Register the application.** Entra admin centre > *App registrations* > *New registration*: name `Sūci`, single tenant, platform
   **Web**, redirect URI `https://<your console>/login/oidc/callback`. Note the *Application (client) ID* and *Directory (tenant) ID*.
2. **Create a client secret.** *Certificates & secrets* > *New client secret*. Put its value in `secrets.ini`, or in a mounted file
   named by `client-secret-file`. Record its expiry date in your key calendar.
3. **Add the claims.** *Token configuration*: *Add groups claim* (security groups, emitted as **Group ID**), and *Add optional claim* >
   *ID* > **amr**. For large tenants, prefer *Groups assigned to the application* (see section 7, "group overage").
4. **Require MFA.** A **Conditional Access** policy for the Sūci application requiring multi-factor authentication (and, if the bank
   uses them, compliant devices or named locations).
5. **Assign users.** *Enterprise applications* > *Sūci* > *Properties*: *Assignment required* = Yes, then assign the groups allowed in.
6. **Record identities in Sūci.** For each person and mirrored group, set `external_id` to the Entra object id.

## 6. Configuring Sūci

```ini
# base.ini (given to the servers with -Dsuci.settings.file=/etc/suci/base.ini,/etc/suci/secrets.ini)
[suci.auth.oidc]
enabled=true
label=Microsoft Entra ID
issuer=https://login.microsoftonline.com/<tenant id>/v2.0
client-id=<application (client) id>
redirect-uri=https://suci.bank.example/login/oidc/callback
subject-claim=oid

# secrets.ini
[suci.auth.oidc]
client-secret=<the client secret>
```

| Setting (`suci.auth.oidc.`) | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Offer sign-in with the provider |
| `label` | `Microsoft Entra ID` | The button's words |
| `issuer` | | The tenant's issuer (HTTPS; plain HTTP only for a provider on the same machine, in development) |
| `client-id`, `client-secret` (or `client-secret-file`) | | From the app registration; the secret is masked everywhere as `••••` |
| `redirect-uri` | | The console's callback, exactly as registered |
| `scopes` | `openid profile email` | |
| `subject-claim` | `sub` | **Set `oid` for Entra ID** |
| `username-claim`, `name-claim` | `preferred_username`, `name` | Used only when creating an account |
| `groups-claim` | `groups` | |
| `require-mfa` | `true` | Production refuses `false` |
| `create-unknown` | `false` | |
| `login-seconds` | `600` | How long a sign-in may take |

These are launch settings: an Admin override row can never change them. Password sign-in stays available for break-glass accounts.
The console needs nothing new: it shows the button when the server offers it.

## 7. Operating it

**Messages people may see, and what they mean**

| The person sees | Cause | What to do |
|---|---|---|
| "You are not known to Sūci yet … your provider id: 7f3c…" | No Sūci person has that `oid` | Add the person with that `external_id`, or turn on `create-unknown` |
| "This installation needs multi-factor sign-in…" | The ID token had no `mfa` in `amr` | Check the Conditional Access policy and the `amr` optional claim |
| "This sign-in did not start in this browser, or took too long" | Callback in another browser, or after ten minutes | Sign in again |
| "Your organisation's sign-in said no: …" | Entra refused (cancelled, not assigned, policy) | Entra's own message follows |
| "Sign-in with your organisation is not available right now" | Sūci could not read Entra's discovery document | Check outbound HTTPS from the servers to `login.microsoftonline.com` |

**Routine work.** Rotate the client secret before it expires (add the new one in Entra, change `secrets.ini`, restart the servers one
by one: the cluster keeps serving). Entra's signing keys rotate by themselves; Sūci follows.

**Known limits, and when they go**

| Limit | Effect | Plan |
|---|---|---|
| Disabling a person in Entra stops new sign-ins, but an **open Sūci session lasts until it expires** (`session-hours`, default 10) | A leaver can keep reading until then | SCIM provisioning (Release 2) ends sessions and memberships at once; meanwhile an administrator can end a session in Sūci |
| **Group overage**: when a person is in more than about 200 groups, Entra sends a link instead of the `groups` claim | Sūci leaves their memberships unchanged | Use "groups assigned to the application"; Microsoft Graph lookup or SCIM in Release 2 |
| Client **secret**, not a certificate | A shared secret to protect and rotate | Certificate (private key JWT) credentials, a later sprint |
| No single sign-out with Entra | Signing out of Sūci does not sign out of Entra, and the reverse | Front- and back-channel logout, later |
| Not yet run against a live tenant | Field behaviour of `amr` and group claims to be confirmed | First pilot bank's test tenant |

## 8. Why this serves regulated banks

- **Strong authentication is enforced, not hoped for:** the production profile will not start unless every ID token must report MFA.
  This supports the authentication requirements banks answer to, such as NYDFS 23 NYCRR 500 (multi-factor authentication), the EBA
  Guidelines on ICT and security risk management and DORA (strong authentication, access control), and OSFI Guideline B-13 (identity and
  access management). *Confirm the exact clauses with compliance for each jurisdiction.*
- **One identity, two decisions:** Entra decides who; Sūci decides what, with scoped, dated roles, separation of duties and four eyes.
  Neither can widen the other.
- **Evidence:** every sign-in (allowed or refused), every membership change from a claim and every role grant is in the audit log;
  group history answers "who could read this on that date" years later.
- **No token in the browser, no secret in the console:** the code exchange and every check happen on the server.

## 9. How it is tested

- `OidcClientTest`: a test provider (`FakeIdp`) that signs real RS256 tokens. Every refusal is exercised: another sign-in's nonce,
  another issuer, another application, expired, future-dated, no MFA, claims changed after signing, `HS256`, `alg: none`; key rotation;
  the authorize address carries PKCE S256 and the nonce.
- `SuciServerTest`: the whole flow through the real server endpoints, with the provider checking the PKCE verifier: start, finish, the
  person found by `oid`, a group joined from the claim and later left (with history), a state used twice, an unknown person, a
  password-only sign-in, an attempt to return to another site.
- `suci-ui/tests/test_oidc.py`: the button appears only when offered; a round trip opens a session; a callback in another browser is
  refused; refusals are explained; a state works once; never back to another site.
