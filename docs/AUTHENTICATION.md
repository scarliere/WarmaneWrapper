# Authentication and ownership

| Context | Evidence and boundary |
| --- | --- |
| Warmane | [Home](https://www.warmane.com/) and [Armory](https://armory.warmane.com/) have public views and separate login navigation. Armory character data can be read by someone other than the owner. No reviewed source establishes an official third-party authorization grant, ownership token or account roster API. |
| Forum | A public post or matching nickname proves no game-account relationship. Member settings and private messages remain untested. |
| UwU | A participant can appear in a log uploaded by another player. Neither the author field nor the combat actor authenticates character control. Upload and account flows were excluded. |
| Raiding | [Public API](https://armory.raiding.site/api) advertises Discord login separately from anonymous JSON reads. Its user lookup lists verified public associations. The private verification challenge, expiry, transfer handling and revocation process remain unknown. |

## Interpreting a link

Given a voluntarily supplied Discord username, the documented public lookup can associate a displayed profile with a realm and character at observation time. Record the assertion issuer, observation time and public profile URL. Describe this as verified by Raiding. A username entered by a visitor does not establish that visitor's Discord identity. No evidence here binds a Warmane account ID or guarantees continuing control. Missing links and unknown users are inconclusive.

Keep account access, Discord authorization, claims and uploads outside discovery. No credentials or .env are needed. Any future authenticated review requires explicit approval for the user's own account and named actions. Exclude session cookies, authorization headers, private messages and account details from artifacts.
