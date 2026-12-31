# WordRoots Project Handoff

This document is a guide for developers and AI assistants continuing work on this project. The project root is the directory containing `manage.py`.

## What the website does

WordRoots is a Django-based literacy learning website for young learners and their grown-ups. Its activities cover four learning trails:

- **Phonics** — sounds, letters, rhymes, and spelling patterns
- **Grammar** — lessons organized by topic
- **Reading** — stories and read-along activities
- **Word Play** — vocabulary, spelling, and puzzles

Learners may be assigned content through a `ContentGroup`. The site also has public information pages, a blog, contact information, and learner login.

Access is multi-tenant: one global Super Admin (Django `/admin/`), Branch Admins who manage only their own branch's learners through a custom `/branch/` dashboard, and learners scoped to a branch. See the "Multi-tenant roles" section below.

## Project structure

- `core/` — shared models, views, middleware, tests, and main website templates
- `activity/`, `grammar/`, `phonics/`, `reading/`, `vocabulary/` — learning content models, views, routes, and activity templates for each area
- `wordroot_literacy/` — Django settings and project URL configuration
- `static/css/`, `static/js/`, `static/img/` — authored frontend styles, scripts, and images
- `media/` — uploaded learning content and images
- `staticfiles/` — collected static output; regenerate it with `collectstatic` rather than editing it directly
- `.venv/` — local Python environment; do not commit it

## Frontend work already completed

The public website and learning discovery experience were refreshed to feel more cohesive, modern, responsive, and welcoming to children. The homepage groups lessons into the four trails, uses child-friendly copy and illustrations, and provides navigation to the site's learning and information pages. Related work includes consistent styling across shared pages and activities, clearer lesson labels, restored activity imagery, Rooty mascot guidance, and spoken directions on supported activities.

The shared design files are:

- `core/templates/base.html` — shared public-page layout and navigation
- `core/templates/index.html` — homepage, learning trails, homepage media sections, and tour targets
- `static/css/wordroots-demo.css` — primary design tokens and homepage styles; also re-maps legacy `main.css` tokens (`--theme`, `--header`, `--text`, `--box-shadow`) to the WordRoots palette so old template widgets (news cards, theme buttons) match the refreshed look
- `static/css/wordroots-content.css` — shared content/activity-page styling
- `static/css/wordroots-media.css` — unified video-course and blog-story cards, grids, headings, and empty states used by the homepage and legacy media pages
- `static/css/wordroots-shell.css`, `wordroots-auth.css` — footer/social and login styling
- `static/js/wordroots-demo.js`, `wordroots-shell.js` — homepage and shared-interface behavior

Activity-specific templates remain in their owning Django apps. When changing an activity, check both its app template and shared styles rather than assuming all activity pages use the same markup.

## Rooty website tour

Visitors and first-time signed-in learners are invited to take a tour; it does not start automatically. The invitation choice is remembered, and a floating Tour control lets visitors restart it. The tour dims the rest of the page, spotlights the current target, and supports Next, Back, Skip, and Escape.

The tour visits the homepage (including the video-courses and blog-story sections), a representative activity in each available trail, About, and visitor login. It handles the grammar topic-list page before opening a grammar activity. Tour state is kept in `sessionStorage` as the tour navigates between pages.

Rooty speaks each step when a voice file is mapped for its step ID in `tourVoiceFiles` (`static/js/wordroots-tour.js`). Voice files live in `Rooty_Voices/` and are served from `static/Rooty_Voices/` and `staticfiles/Rooty_Voices/`. If a step has no mapped file, playback is skipped gracefully and Next keeps working; when a browser blocks cross-page autoplay, Next first acts as "Play voice". Homepage video/blog steps (`home-video-courses` / `video_course.intro`, `home-blogs` / `blog_list.intro`) currently use `blog_list.intro.mp3` only for the blog step — the video step has no dedicated voice file yet.

Key files:

- `static/js/wordroots-tour.js` — tour steps, cross-page state, navigation, preview registration, and spotlight behavior
- `static/css/wordroots-tour.css` — tour panel, invitation, overlay, and responsive styles
- `core/templates/website_tour_controls.html` — shared invitation, Tour button, panel, and POST forms
- `core/templates/base.html`, `core/templates/index.html`, `core/templates/login_modal.html` — tour resources, page context, and controls
- `core/templates/about.html`, `blog_detail.html` — public-page tour targets
- `core/templates/blog_list.html` — legacy blog listing template; `/blogs/` now redirects to the homepage blog section
- `core/templates/index.html` — homepage blog and video-course sections, empty states, and matching primary navigation
- `static/css/wordroots-media.css` — styling for the homepage blog and video-course sections
- `core/models.py` and `core/migrations/0004_user_website_tour_prompted.py` — signed-in learner's remembered invitation choice
- `core/views.py` and `wordroot_literacy/urls.py` — endpoints that save the account choice and register preview activities

Visitor prompt choice is saved in browser `localStorage`; signed-in learners' choice is stored on their account. The account field migration must be applied in a deployment with `manage.py migrate`.

## Visitor activity allowance and saved progress

Visitors can open one activity per learning trail. Reopening the same activity is allowed; trying another activity in that trail sends them to login with the requested URL preserved. The allowance is stored in a signed, HttpOnly session cookie.

Rooty's representative tour activities are exempt from consuming that allowance. The tour registers the exact activity paths in the visitor's Django session; the middleware exempts only those registered paths. Ordinary lesson visits continue to use the existing allowance.

Relevant files:

- `core/middleware.py` — enforces visitor limits and checks the session-scoped tour preview paths
- `core/activity_progress.py` — maps activity route names to the four trails and records signed-in progress
- `core/views.py` — progress-saving and tour endpoints
- `core/tests.py` — visitor limits, saved progress, and tour behavior tests

Keep the route-name-to-trail mapping in `core/activity_progress.py` consistent with the activity URL names in `wordroot_literacy/urls.py`. The grammar list route is spelled `gramamr_activity_list` in the existing project; the tour currently accounts for that spelling.

## Multi-tenant roles: Super Admin, Branch Admin, Learners

Roles live on the existing `core.User` model as `role` (`super_admin | branch_admin | learner`, default `learner`) plus a nullable `branch` FK. A new `Branch` model stores `name`, unique `code` (slug), `address`, `contact_person`, `contact_email`, `contact_phone`, `logo`, `is_active`, and timestamps.

Rules enforced in `core/models.py` (model `clean()`/`save()`) and in Django admin forms:

- Only one Super Admin account (conditional unique DB constraint + validation); Super Admin is global (`branch=NULL`) and is the only superuser/staff.
- Branch Admin must belong to a branch and cannot be a superuser.
- Learners cannot be superusers.
- Existing users are **not** auto-mapped to branches; the backfill migration only promotes existing superusers to `super_admin`. Super Admin assigns branches manually in `/admin/core/user/`.

Relevant files and migrations:

- `core/models.py` — `Branch`, `User.role`, `User.branch`, validation
- `core/migrations/0005_branch_roles.py` — schema
- `core/migrations/0006_backfill_user_roles.py` — data backfill (superusers → `super_admin`, everyone else stays `learner` with `branch=NULL`)
- `core/admin.py` — `BranchAdmin`, role/branch fieldsets, admin form validation (single super admin, branch rules)
- `wordroot_literacy/urls.py` — patches `admin.site.has_permission` so Django `/admin/` is Super Admin only
- `core/views_auth.py` — `RoleBasedLoginView` redirects: super admin → `/admin/`, branch admin → `/branch/`, learner → `/` (or `next`)
- `core/templates/base.html`, `core/templates/index.html` — role-aware nav links (Admin / Branch dashboard) shown only to the matching role

`ContentGroup` remains global and Super-Admin-managed; content access rules were not changed.

## Branch dashboard (`/branch/`)

A custom, non-Django-admin dashboard for Branch Admins, scoped strictly to `request.user.branch`:

- `/branch/` dashboard with branch stats and learner overview
- `/branch/learners/` learner list/search
- `/branch/learners/add/` create learner (username, password, name/email, `content_group`)
- `/branch/learners/<id>/` read-only learner detail with saved progress and scorecards
- `/branch/learners/<id>/edit/` edit learner (password optional on edit)

Relevant files:

- `core/decorators.py` — `branch_admin_required`
- `core/forms.py` — `BranchLearnerForm` (sets role=`learner`, forces the admin's branch, optional password on edit)
- `core/branch_views.py` — all queries/object lookups filtered by `branch` + `role=learner` (cross-branch access returns 404); handles branch-admin accounts with no branch via `branch/no_branch.html`
- `core/templates/branch/` — `base.html`, `dashboard.html`, `learner_list.html`, `learner_form.html`, `learner_detail.html`, `no_branch.html`

## Video courses

Super Admin manages video lessons; learners see them as a homepage section (not a separate page).

- `core.VideoCourse` (`core/models.py`): `title`, `description`, `thumbnail`, `video_file` (upload) **or** `video_url` (YouTube/Vimeo/external, auto-converted to an embed URL), `is_published`, `display_order`, timestamps; migration `core/migrations/0007_video_courses.py`
- `core/admin.py` — `VideoCourseAdmin` (list/filter/search, publish + order editable); only reachable by Super Admin
- `core/views.py` — `index_view` passes `home_videos` and `home_blogs`; `/video-courses/` → `/#video-courses`, `/blogs/` → `/#blogs`; `/blogs/<pk>/` still renders `blog_detail.html`
- `core/templates/index.html` — `#video-courses` and `#blogs` homepage sections (hero/heading, media grid, friendly empty states) and matching nav/library links
- `core/templates/video_courses.html`, `blog_list.html` — legacy templates kept for direct rendering; styled consistently via `wordroots-media.css`
- `static/css/wordroots-media.css` — all video/blog card, grid, heading, and empty-state styling

## Super admin (Django admin) theming

The `/admin/` UI is themed to match WordRoots using Jazzmin without removing any admin features:

- `wordroot_literacy/settings.py` — `JAZZMIN_SETTINGS` (WordRoots branding, logo, search models incl. `Branch`/`User`/`ContentGroup`/`VideoCourse`, sidebar order/icons, `custom_css`) and `JAZZMIN_UI_TWEAKS` (light theme, fixed sidebar/navbar, UI builder hidden)
- `static/css/wordroots-admin.css` — admin theme layer: warm background, branded sidebar/header, rounded cards/tables/forms, teal primary buttons, polished login page
- Logo notes: `site_logo_classes` is empty so the logo is not circle-cropped; `.brand-link .brand-image` uses `object-fit: contain`; collapsed sidebar hides the wide logo and shows compact brand text, hover-expand restores the full logo without clipping

## Browser-tab favicon (Rooty)

Every page shows the Rooty mascot in the browser tab:

- Generated assets: `static/img/logo/favicon.ico` (16/32/48/64 multi-size), `rooty-favicon.png` (64), `rooty-favicon-192.png`, `rooty-favicon-512.png` (square, transparent, derived from `static/img/demo/rooty-bird.png`)
- Icon links (ico + 64/192 PNG + apple-touch-icon, cache-busted `?v=1`) in `core/templates/base.html`, `index.html`, `login_modal.html`, `branch/base.html`
- `JAZZMIN_SETTINGS["site_icon"]` points at `img/logo/rooty-favicon-192.png` so the admin tab shows Rooty too
- Note: browsers cache favicons aggressively; a hard refresh or new favicon URL version may be needed to see the change

## Running and checking the project

See [DEPLOYMENT.md](./DEPLOYMENT.md) for environment-variable configuration,
ngrok use, Passenger setup, static/media handling, and production release steps.

From the project root:

```bash
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Install dependencies from `requirements.txt` if the virtual environment is not available. After changing authored static assets, refresh deployment output with:

```bash
./.venv/bin/python manage.py collectstatic --noinput
```

Useful checks:

```bash
./.venv/bin/python manage.py check
./.venv/bin/python manage.py makemigrations --check --dry-run
node --check static/js/wordroots-tour.js
```

Migrations added for this work: `core/0005_branch_roles`, `core/0006_backfill_user_roles`, `core/0007_video_courses` — all applied on the local development database; a deployment must run `manage.py migrate` before these features work.

The focused `core.tests.ActivityProgressTests` suite has passed (14 tests) with a test-only `MIGRATION_MODULES` override that disables migrations for the local Django apps. The default clean test database setup has a pre-existing issue: `activity.0002_initial` assumes `core_category.id=1` already exists. Do not change production migrations just to work around that test setup without first investigating the migration history. Django also reports an existing warning that the project bundles unsupported CKEditor 4.

## Guidance for future changes

- Reuse the shared templates, CSS, and tour controls; avoid introducing a second frontend for the same page.
- Keep learning routes, visitor allowance logic, and `ACTIVITY_TRAIL_CATEGORIES` in sync.
- Do not edit `staticfiles/` as source; edit `static/` and run `collectstatic`.
- Avoid changing unrelated backend models, content access rules, or existing activity behavior when making frontend changes.
- Preserve existing user data and do not commit local databases, uploaded content, virtual environments, or credentials.
- Keep role/branch invariants intact: never auto-assign existing users to a branch, keep exactly one Super Admin, keep `/admin/` Super Admin only, and keep every branch dashboard query scoped to `request.user.branch`.
- Homepage media sections (`#video-courses`, `#blogs`) are the source of truth for video/blog presentation; style them through `wordroots-media.css` and the `wordroots-demo.css` tokens rather than adding new one-off colors.
- Product sales tools are under `/product/`: super admins manage global pricing and view reports; marketing users manage owned leads; Razorpay setup payments activate a branch and create a branch-admin account.
- Product records are in `core.models.ProductSettings`, `MarketingLead`, `MarketingActivity`, `SchoolSubscription`, `Payment`, `AccountInvitation`, and `ProductAuditLog`. Keep Razorpay secret and webhook values only in `.env`.
- The homepage video-course tour step uses `video_course.intro`, mapped to `static/Rooty_Voices/Home.video.mp3` in `wordroots-tour.js`.
- After editing authored CSS/JS, bump the `?v=` cache-buster in `base.html`, `index.html`, and `login_modal.html`, then run `collectstatic`.
- Favicon and tour voice files must exist in both `static/` and `staticfiles/` (via `collectstatic`) — serving reads from `staticfiles/`.
