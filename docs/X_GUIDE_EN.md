# X: CLI Media Studio publishing

[繁體中文](X_GUIDE.md) · **English**

**The free X browser publishing route requires a subscription and actual Media Studio access.** The official API route belongs to the separate paid add-on, which is not on sale yet; this does not establish support for free or Basic accounts.

This requirement exists because non-subscribers are limited to **140-second, 512 MB** video uploads and cannot use the Media Studio media-management and custom-thumbnail workflow on which the free browser route depends. CrossCast's free X browser backend uploads videos and sets production thumbnails through Media Studio, so that route supports subscription accounts with that access. Login or payment alone does not establish access; the CLI checks the library entry and managed account before selecting media. [Official upload limits](https://help.x.com/en/using-x/x-videos) · [Media Studio access](https://help.x.com/en/using-x/media-studio).

**0.3.1 alpha:** `vpub auth login x` opens the official login window once. Later `publish` commands reuse CrossCast's dedicated profile headlessly: check account → upload to Media Studio → apply the production thumbnail → fill exact source-aware post text → submit once → read back the original status. This is a scripted official website workflow, not an X API client. X may treat CrossCast's dedicated browser as a new device and ask for a check or account recovery: finish it yourself on X's own page; CrossCast never answers it.

```sh
vpub auth login x
vpub auth status x
vpub init --video final.mp4 --language zh-Hans --platforms x --out x.json
# Host prepares source-aware copy (English only, or original plus English) and the production cover.
vpub plan x.json
vpub publish x.json --confirm CURRENT_PLAN_HASH
vpub verify RECEIPT_KEY
vpub works x
```

Use `expected_identity` for the intended handle. Media Studio access is checked before upload, including the managed account identity. If processing or a selector fails before Post, `resume KEY` can reopen the same saved media; after Post it only verifies. While a Library tile's `Loading N%` keeps moving, the file is not opened and the wait goes on, for most of one command's 30 minutes; a file that can't go up in that time stops with `upload_too_slow`. If the browser closed before Media Studio had the whole file, Library holds no file of its name: `resume` looks for one for a minute, loads Library again and looks for another minute, and only then uploads the file once more. A file of that name it sees is opened, not uploaded again. If Library is slow, or later uploads have pushed the file down the list, resume may not see it and uploads it again; two files of one name then stop the attempt until one of them is deleted in Media Studio. This recovery comes from a field run's interrupted 61 MB upload and has not itself been run on a real account yet. A plan can set `existing_media_url` to a clip's own page in Media Studio, and it then posts that clip with no upload, provided the page's file has this video's `crosscast-<hash>` name. An existing receipt stops `vpub publish` from starting the same attempt again. `--draft-only` stops at preview, which is not a guaranteed persistent post draft. This route uses current account audience and does not alter protected-account settings.

**0.17.0 alpha: a look in Library before uploading, and a reason for every stop.** Before a new upload, CrossCast looks in Media Studio's Library for a clip already named for this file (`crosscast-<hash>`, from the start of the file's SHA-256). One such clip is opened and used, with no upload. Two stop the attempt with `x_media_listed_twice` before anything is uploaded or clicked. The look ends once what Library shows has held still for 3 seconds. A Library with nothing in it shows nothing, so the look waits a minute, loads Library again and waits another minute: on an account whose Library is empty, the first upload starts about two minutes later. Only what Library shows without scrolling is looked at. When a clip can't be opened, the stop now has a code of its own: `x_media_listed_twice` (keep one of the clips, then `vpub resume`), `x_media_failed` (Media Studio says the clip failed; delete it there yourself, then `vpub resume`), `x_media_processing` (try again later), `x_media_no_form` (listed, but its page showed no form CrossCast could use; go and look) or `x_media_not_listed` (never listed while CrossCast waited, so uploading again is safe). Each of these stops keeps its last look in the receipt as counts and yes-or-no answers with no words from the page, and `vpub audit export` carries it as `last_look`. CrossCast never deletes anything in Media Studio. The words Media Studio shows for a clip that is processing or failed haven't been seen on a real account, and all of this has run only against copies of the page, not on a real account.

Production cover upload and episode-two publication were observed; [validation](VALIDATION_EN.md) records the repairs and limits. Custom thumbnails require actual Media Studio access; a subscription alone is not a guarantee. Native AI-label control was not observed in Studio, so this route retains the explicit AI-generated caption disclosure.

## Eligibility and official limits

This project's free browser publishing route supports subscription accounts with actual Media Studio access. A free account's short-video allowance does not make it a supported publishing route here. X's general web-upload guide lists 140 seconds and 512 MB for non-subscribers; Studio thumbnail and media-management features require the appropriate access. [General upload limits](https://help.x.com/en/using-x/x-videos) · [Media Studio access](https://help.x.com/en/using-x/media-studio).

The official legacy tier table excludes Media Studio from Basic and includes it in Premium/Premium+. Other newer plans also exist; the actual account entitlement is decisive. Do not promise support for every paid plan. [Official tiers](https://help.x.com/en/using-x/x-premium). Checked 2026-10-30.

## Scheduling, folders and X's two websites

- **Scheduling.** Put a future `schedule` (an ISO time with an explicit time zone) in the X entry of the manifest. CrossCast fills Media Studio's own calendar and clock in this computer's time zone, reads them back and saves once. CrossCast reads Studio's schedule page once before the upload. Before its time, one new row there with exactly its words, its date and time and a video makes the receipt `SUBMISSION_VERIFIED` in phase `scheduled`. A row has no ID and doesn't say which video, and an identical row added by someone else after that first read would pass too. If a row like it was already there, or the first read couldn't tell, it stays `SUBMITTED_UNVERIFIED` until you look. After the time has passed, `vpub verify` confirms the post only from one new post with exactly its words, at about that time, showing the video Media Studio numbered; if that number cannot be read, it names the post as a `candidate_id` for you to check. On the one real post checked, a video with a custom cover showed no readable number, so this check would name a candidate rather than confirm. On a real account a post was scheduled this way and cancelled before its time; the row check was written from what that run saw and hasn't itself run there. No scheduled post has reached its time. To cancel one, open that page, hover over its row, press its Delete, then the red Delete. CrossCast has no command for this, and the clip stays in the Library until you delete it. The API route cannot schedule.
- **A cover on a vertical video.** On a real post a 3:4 cover was stored at 900×1200, but the public post shows it in the video's 9:16 frame, which clipped both edges of its title. Keep important words away from the edges. A landscape film's 16:9 cover hasn't been checked on its public post yet.
- **A video's length.** If the X entry of a plan has `duration_seconds`, CrossCast checks the file's video shows that length, within a second, before composing the post, and stops with `video_unverified` if it can't. Its picture size isn't checked, since a 1920×1080 film's preview played at 480×270.
- **Two websites.** X serves two versions of its website and CrossCast detects which one the account gets; so far a signed-in account gets the earlier one. A page that matches neither stops with an error; read that attempt's receipt (its `state`, `submitted_at` and `platform_writes`) to see whether anything had already gone out.
- **Bookmark folders** need X Premium. On the earlier site, listing, creating, renaming and deleting folders and adding a post to a folder were confirmed on a real account (a first add had gone in but was reported as unconfirmed, because CrossCast gave up waiting for X's answer; that wait is fixed). A post comes out of a folder through the share menu on the folder's own page; that worked by hand. Through CrossCast the first try ran out of time in the background browser before anything was recorded, and the second made one recorded press and ended unconfirmed, because the page showed no folder control when CrossCast went to read the result back (probably a page redraw; the control now gets a moment to come back). A later try through CrossCast was confirmed, with a separate read showing the folder empty.
- **Drafts.** `vpub init --draft-only` stops at the composer preview with the media saved in Media Studio (`PREVIEW_READY`); that is not a confirmed saved draft.

## Historical native-browser guide

The following records describe earlier host-operated tests; current CLI support is stated above.

[繁體中文](X_GUIDE.md) · **English**

This release provides **in-app-browser handoff**: sign-in URL, one post body, account checks, media snapshots, single submission and receipt validation. A host agent must operate the official site. One X publication has now been read back in the signed-in UI; a standalone API publisher and full-playback acceptance remain incomplete.

**Live test:** Ready media, English text and AI disclosure survived a saved-draft reopen. The user then explicitly authorized publication; the same draft was submitted and the original status read back. It was not deleted. Self-only tests must use draft-only mode, which forbids final submission until explicit authorization changes the mode.

```sh
vpub onboard --platforms x
vpub init --video final.mp4 --out x-publish.json --platforms x
# Review identity and text
vpub plan x-publish.json
vpub publish x-publish.json --confirm CURRENT_PLAN_HASH
```

Set `expected_identity` to the handle visible in the signed-in profile, without `@`. Confirm the account in the same browser before `browser begin`; let the user choose the sign-in method.

- **Text:** `plan.platforms.x.post_text` combines title, description and hashtags. `ai_generated: true` adds an AI disclosure. Use the complete generated `post_text` without silently rewriting or truncating it.
- **Audience:** Account/current UI audience applies; this is not an individual private-video switch and does not change protected-account settings.
- **Limits:** Check the website's weighted character counter, media validation and account limits; do not treat Python string length as X's counter. Inspect duration/size/format first, stop on mismatch, and do not silently trim or assume paid privileges.
- **Submit:** Wait for processing, check exact text/audience, submit once; inspect the original post after an uncertain result.
- **Receipt:** Read back the status URL, numeric ID, original handle, exact `post_text` and source fields. Validation rejects a different author, mismatched ID or altered disclosure/text.

X's web-upload guide currently lists 140 seconds and 512 MB for non-subscribers, with different paid limits; validate the actual account UI as well. [Official source](https://help.x.com/en/using-x/x-videos) (checked 2026-10-29).

This native handoff does not cover discovery, work listings, analytics, comments or the inbox; those are separate commands now (`vpub works x`, `vpub stats x`, `vpub comments`, `vpub messages` and `vpub dm`, see the [feature scope](FEATURES_EN.md)). Do not describe this handoff itself as a full X CLI.

## Custom thumbnails and subscription

**Custom thumbnails on the free browser route use subscription-gated Media Studio.** Official guidance limits Studio access to verified subscribers. Its library offers Change thumbnail with a video frame or uploaded image matching the video aspect ratio. Ordinary post composition is a different surface; payment alone does not prove that the library is ready.

[Official access](https://help.x.com/en/using-x/media-studio) · [Official thumbnail guidance](https://help.x.com/en/using-x/media-studio-faqs) (checked 2026-10-29).

**Tier:** Media Studio is included with Premium and Premium+, not Basic. [Official tier comparison](https://help.x.com/en/using-x/x-premium).

**Follow-up test, 2026-10-29:**

The library initially failed to initialize. A single direct Upload Media attempt succeeded and exposed media details. Change thumbnail → upload accepted the matching 16:9 production cover; artwork and metadata survived closing/reopening. Newly authorized Studio publication produced a new status with the original cover. The previous status was retained. This is host-UI validation, not a standalone Studio API or dedicated CLI cover-receipt command.

Workflow: verify account/media → upload or select existing media → Change thumbnail → upload same-ratio artwork → read back → Post when authorized → verify the status URL. Library media IDs differ from post IDs. Uploading media is not publication and does not replace an earlier post.

This Studio post retains the AI-generated text disclosure, but the native Made with AI badge was not observed. Text disclosure is not proof of the native label. Full playback and mobile presentation remain separate checks.

Related links: [Draft procedure](DRAFT_TESTING_EN.md)

