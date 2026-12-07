/* CrossCast local console. It only reads: every request goes to this console's own address, carries the token this page was
   served with, and changes nothing. The commands it shows are for a person to copy; nothing here runs them. */
'use strict';

(function () {
  const TOKEN = (document.querySelector('meta[name="csrf-token"]') || {}).content || '';
  const PLATFORMS = ['bilibili', 'youtube', 'douyin', 'instagram', 'x'];
  const MONO = { bilibili: 'B', youtube: 'Y', douyin: 'D', instagram: 'I', x: 'X' };
  const VIEWS = ['dashboard', 'queue', 'composer', 'settings'];
  const CATEGORIES = ['verified', 'unverified', 'incomplete', 'waiting', 'rejected', 'draft', 'deleted', 'other'];
  const LANGUAGES = ['zh-Hans', 'zh-Hant', 'en', 'ja', 'und'];

  // The one dictionary. Simplified Chinese first; English beside it, key for key.
  const STRINGS = {
    zh: {
      skip: '跳到主要内容',
      brand_sub: '本机控制台',
      nav_label: '视图',
      view_dashboard: '概览',
      view_queue: '发布队列',
      view_composer: '预检',
      view_settings: '设置',
      rail_note: '只读本机记录。不连接任何平台，也不运行任何命令。',
      kbd_hint: '快捷键 1–4 切换视图 · R 刷新',
      read_only: '只读',
      refresh: '刷新',
      theme_to_light: '切换为浅色主题',
      theme_to_dark: '切换为深色主题',
      kpi_total: '总记录',
      kpi_verified: '已核实',
      kpi_attention: '待处理',
      kpi_signed_in: '本机登录痕迹',
      lang_button: 'EN',
      lang_button_label: 'Switch to English',
      title_suffix: 'CrossCast 控制台',
      loading: '正在读取本机记录…',
      load_failed: '读不到本机记录（{code}）。确认运行 vpub ui 的窗口还开着，然后刷新。',
      stale_page: '这个页面来自上一次启动的控制台。重新加载页面即可继续。',
      reload: '重新加载',
      copy: '复制',
      copied: '已复制',
      select_to_copy: '已选中，按 Ctrl+C 复制',
      not_run_note: '这些命令只供复制，控制台不会运行它们。',
      yes: '是',
      no: '否',
      p_bilibili: 'Bilibili',
      p_youtube: 'YouTube',
      p_douyin: '抖音',
      p_instagram: 'Instagram',
      p_x: 'X',
      cat_verified: '已核实',
      cat_unverified: '已提交未核实',
      cat_incomplete: '未完成',
      cat_waiting: '等你操作',
      cat_rejected: '被拒绝',
      cat_draft: '草稿或预览',
      cat_deleted: '已删除',
      cat_other: '其他状态',
      headline_attention: '{n} 条发布需要你处理。',
      headline_attention_one: '1 条发布需要你处理。',
      headline_clear: '没有需要你处理的发布。',
      headline_empty: '还没有发布记录。',
      lede_counts: '本机共有 {total} 条发布记录，其中 {verified} 条已核实，{drafts} 条是草稿或预览。',
      lede_recent: '最近 30 天有 {n} 条记录有变动。',
      lede_last: '最近一次核实是 {platform} 上的「{title}」，{when}。',
      lede_last_untitled: '最近一次核实在 {platform}，{when}。',
      empty_lede: '准备好第一个视频后，这里会显示它在每个平台的进展。可以先在命令行做这两步：',
      empty_step_doctor: '检查这台电脑是否准备好',
      empty_step_onboard: '登录你要发布的平台',
      stop_title: '发布已暂停。',
      stop_reason: '原因：{reason}',
      stop_clear: '查看原因后，只有你本人可以在命令行解除：',
      busy_now: '现在有一个发布命令正在运行，记录可能马上会变。',
      unconfirmed: '另有 {n} 个回复、私信、点赞等操作尚未确认，可用 vpub status 查看。',
      sec_platforms: '平台',
      platforms_note: '这里只看本机文件。登录现在是否仍然有效，只有在线检查能确认；在线检查会连接平台，所以控制台不做。',
      evidence_recorded: '本机记录了登录',
      evidence_recorded_who: '账号 {who}',
      evidence_recorded_when: '{when} 核实',
      evidence_saved: 'bili-cli 保存了登录凭证文件',
      evidence_token: '本机保存了官方 API 授权',
      evidence_profile_only: '有专用浏览器文件夹，但没有核实记录',
      evidence_none: '本机没有登录记录',
      route: '路线：{method}',
      live_tested: '这条路线做过真实上传测试',
      live_untested: '这条路线还没有真实上传测试的记录',
      live_check: '是否仍有效：未知。在命令行确认：',
      sec_stats: '发布统计',
      stats_note: '按每条记录最后一次变动的时间统计。',
      col_7: '近 7 天',
      col_30: '近 30 天',
      col_all: '全部',
      stats_empty: '还没有可统计的记录。',
      sec_computer: '这台电脑',
      computer_ready: '本机检查通过。已安装不代表已登录，也不代表能在你的账号上发布。',
      computer_issues: '本机检查发现 {n} 个问题：',
      computer_issues_one: '本机检查发现 1 个问题：',
      fact_version: 'CrossCast 版本',
      fact_python: 'Python',
      fact_chrome: 'Google Chrome',
      fact_bili: '内置 bili-cli',
      fact_patchright: 'Patchright',
      fact_addon: '付费附加组件',
      found: '已找到',
      not_found: '未找到',
      installed: '已安装',
      not_installed: '未安装',
      not_on_sale: '尚未开售',
      doctor_more: '完整的本机检查：',
      queue_intro: '每个视频在每个平台的一次尝试。点一行查看它的回执。',
      filter_label: '筛选',
      filter_all: '全部',
      filter_attention: '需要处理',
      filter_verified: '已核实',
      filter_drafts: '草稿',
      queue_empty: '队列是空的。',
      queue_empty_lede: '用 vpub prepare 准备一个视频，再用 vpub go 发布，这里就会出现它在每个平台的进展。',
      queue_filtered_empty: '没有符合这个筛选的记录。',
      queue_truncated: '只显示最近 {n} 条。全部记录可在命令行读取：',
      unknown_video: '没有记录视频文件',
      untitled: '无标题',
      needs_you: '需要处理',
      needs_parts: '需要处理：{parts}还没加上',
      dismissed: '已由本人检查并移出待处理',
      slip_issuer: 'CrossCast 回执',
      d_platform: '平台',
      d_method: '路线',
      d_state: '状态代码',
      d_work: '作品 ID',
      d_url: '网址',
      d_updated: '更新于',
      d_started: '开始于',
      d_account: '账号别名',
      d_video: '视频文件',
      d_phase: '停在',
      d_progress: '上传进度',
      d_pressed: '已按下最终发布',
      d_platform_status: '平台状态',
      d_key: '记录键',
      url_note: '网址只作为文字显示，控制台不会打开平台页面。',
      sec_error: '出了什么事',
      error_none: '回执里没有错误记录。',
      sec_left: '还没完成的部分',
      left_chapters: '章节',
      left_widgets: '互动组件',
      left_collection: '合集',
      left_default: '作品本身已发布并核实，只是这些部分还没加上。平台准备好后，vpub verify 会补上。不要重新上传。',
      sec_next: '安全的下一步',
      next_none: '没有可以推进它的命令，只能由你本人在平台上查看。',
      sec_dismiss: '你亲自查看过平台之后',
      dismiss_note: '可以把它移出待处理。记录会保留，同一个文件也不会再上传到这个平台。这一步要你在命令行用 --person-checked 明确确认。',
      unreadable: '这条记录没能完整读出；vpub receipts 会按原样列出它。',
      close: '关闭',
      why_verified: '已经在平台上读回这条作品。',
      why_unverified: '可能已经提交到平台，但还没有读回确认。不要再上传一次，先用下面的命令核对。',
      why_incomplete: '它在完成之前停下了。下面的命令会先检查保存的状态再接着做，不会重复提交。',
      why_waiting: '它在等你在平台的官方页面上完成一步。',
      why_rejected: '平台拒绝了这次尝试。重试需要新的证据，见下面的命令。',
      why_draft: '只保存了草稿或预览，没有发布。',
      why_deleted: '记录显示它已经删除。',
      why_other: '这个状态没有专门的说明，请看下面的下一步。',
      why_PREPARATION_INCOMPLETE: '它在最后一次按下发布之前就停下了，没有提交。vpub resume 会接着做，不会按两次。',
      why_SUBMITTED_UNVERIFIED: '已经按下发布，但还没在平台上读回这条作品。不要再上传；用下面的命令核对原来的作品。',
      why_UNKNOWN: '结果不明，可能已经提交。不要再上传；先核对。',
      why_IN_PROGRESS: '这次尝试还没有结束，或者命令在中途停下了。',
      why_EXISTING_VERIFIED: '这是平台上已有的作品，由你关联并核实过。',
      state_SUBMISSION_VERIFIED: '已核实',
      state_EXISTING_VERIFIED: '已关联并核实',
      state_AGENT_REPORTED_VERIFIED: '助手报告已发布',
      state_AGENT_REPORTED_DELETED: '助手报告已删除',
      state_SUBMITTED_UNVERIFIED: '已提交，未核实',
      state_UNKNOWN: '结果不明',
      state_PREPARATION_INCOMPLETE: '准备未完成',
      state_IN_PROGRESS: '进行中',
      state_WAITING_FOR_USER: '等你操作',
      state_WAITING_FOR_BROWSER: '等待浏览器',
      state_BROWSER_IN_PROGRESS: '在官方页面进行中',
      state_PREVIEW_READY: '预览已就绪',
      state_DRAFT_SAVED: '草稿已保存',
      state_PLATFORM_REJECTED: '平台拒绝',
      state_BROWSER_VERIFICATION_REQUIRED: '需要在浏览器核实',
      state_DELETE_PENDING: '等待删除',
      composer_intro: '边写边检查标题、描述和标签。规则和 vpub plan 相同；最终以各平台自己的计数为准。这里不保存任何东西。',
      f_title: '标题',
      f_description: '描述',
      f_tags: '标签',
      f_tags_hint: '用逗号分隔',
      f_platforms: '平台',
      f_ai: 'AI 生成内容',
      f_ai_hint: 'X 和 Instagram 的帖子末尾会加一行声明',
      f_language: '内容语言',
      f_x_method: 'X 路线',
      x_browser: '浏览器（Media Studio）',
      x_api: '官方 API（付费附加组件）',
      'lang_zh-Hans': '简体中文',
      'lang_zh-Hant': '繁體中文',
      lang_en: 'English',
      lang_ja: '日本語',
      lang_und: '未指定',
      results_label: '检查结果',
      checking: '正在检查…',
      start_typing: '输入标题后，这里会显示每个平台的检查结果。',
      all_pass: '所选平台都能通过。',
      some_fail: '{n} 个平台需要修改。',
      some_fail_one: '1 个平台需要修改。',
      no_platforms: '至少选一个平台。',
      pass: '可以',
      fail_n: '{n} 处要改',
      unsafe_text: '这些文字看起来含有密码、密钥或登录信息，所有平台的方案都会拒绝它。',
      flag_link_or_contact: '含有链接或联系方式。不会被拒绝，但请确认你是有意公开它。',
      flag_private_path: '含有像本机文件夹的路径。不会被拒绝，但请确认你是有意公开它。',
      c_title_present: '标题不能为空',
      c_title_length: '标题',
      c_title_one_line: '标题只能有一行',
      c_title_angle_brackets: '标题里有 < 或 >，YouTube 不接受',
      c_description_length: '描述',
      c_description_characters: '描述里有不能使用的字符',
      c_description_bytes: '描述（UTF-8 字节）',
      c_description_angle_brackets: '描述里有 < 或 >，YouTube 不接受',
      c_tags_format: '每个标签都不能为空，也不能含逗号或换行',
      c_tags_count: '标签数量',
      c_tag_budget: '标签总长度',
      c_caption_units: '说明加话题（UTF-16 单位）',
      c_hashtags_format: '话题标签只能有字母、数字和下划线，不能有空格',
      c_caption_length: '帖子全文',
      c_post_weighted_length: 'X 帖子加权字数',
      x_invalid: 'X 文本里有不支持的字符',
      x_remaining: '剩余 {n}',
      x_over: '超出 {n}',
      x_of: '上限 {limit}，本机预估',
      x_note: '中日韩文字和表情计 2，网址计 23；以 X 编辑器的计数为准。',
      hint_at: '第 {line} 行第 {column} 列：',
      hint_replace: '把',
      hint_with: '改成',
      hint_context: '附近：{context}',
      hint_remove: '删掉它，或换成 ‹ › 这类相似符号',
      post_preview: '会发出的帖子',
      composer_no_save: '预检只计算，不保存方案，也不会发布。要发布，请在命令行运行 vpub prepare，再运行 vpub go；它们会再检查一次，并要你确认。',
      sec_folders: '本机文件夹',
      folders_note: '控制台只读取这些位置，不会改动它们。',
      dir_home: 'CrossCast 数据',
      dir_config: '设置文件',
      dir_ledger: '发布账本',
      dir_browser_receipts: '浏览器回执',
      dir_snapshots: '视频私有副本',
      dir_audit: '审计记录',
      dir_bili_cli: 'bili-cli 数据',
      dir_profile: '{platform} 专用浏览器文件夹',
      set_by_env: '由 {name} 指定',
      set_by_default: '默认位置',
      exists: '存在',
      missing: '尚未建立',
      sec_profiles: '专用浏览器文件夹',
      profiles_note: '每个平台在自己的 Chrome 文件夹里登录，不读取你平时用的浏览器的 cookie。',
      sec_prefs: '偏好',
      prefs_note: '这里只显示。更改要在命令行运行：',
      pref_report_language: '报告语言',
      pref_preferred_platforms: '常用平台',
      pref_show_first: '发布前先给你看',
      pref_unset: '未设置',
      pref_auto: '自动',
      pref_invalid: '设置文件读不出来。用 vpub doctor 查看原因；控制台没有改动任何设置。',
      sec_stop: '暂停开关',
      stop_off: '没有暂停。',
      stop_on: '已暂停。',
      stop_note: '暂停和解除都只在命令行进行，解除前请先查看原因。',
      sec_license: 'Pro 附加组件',
      license_state: '尚未开售。',
      license_key: '许可证密钥',
      license_activate: '激活',
      license_disabled: '开售前不能激活。开售后，激活也会是命令行里由你明确确认的一步；控制台不会替你激活，也不会联网。',
      license_slot: '设置项 {key}（在 config.json 中）：',
      license_configured: '已填写',
      license_unset: '未填写',
      sec_console: '这个控制台',
      console_address: '地址',
      console_mode: '模式',
      console_mode_value: '只读；每次启动都生成新的访问令牌',
      console_stop: '停止',
      console_stop_value: '在运行 vpub ui 的窗口按 Ctrl+C',
      time_unknown: '时间不明'
    },
    en: {
      skip: 'Skip to the main content',
      brand_sub: 'Local console',
      nav_label: 'Views',
      view_dashboard: 'Overview',
      view_queue: 'Release queue',
      view_composer: 'Preflight',
      view_settings: 'Settings',
      rail_note: 'Reads local records only. It contacts no platform and runs no command.',
      kbd_hint: 'Press 1–4 to switch views · R to refresh',
      read_only: 'Read-only',
      refresh: 'Refresh',
      theme_to_light: 'Switch to light theme',
      theme_to_dark: 'Switch to dark theme',
      kpi_total: 'Total records',
      kpi_verified: 'Verified',
      kpi_attention: 'Needs you',
      kpi_signed_in: 'Local sign-in',
      lang_button: '中文',
      lang_button_label: '切换到中文',
      title_suffix: 'CrossCast console',
      loading: 'Reading local records…',
      load_failed: 'Local records could not be read ({code}). Check that the window running vpub ui is still open, then refresh.',
      stale_page: 'This page came from an earlier run of the console. Reload it to carry on.',
      reload: 'Reload',
      copy: 'Copy',
      copied: 'Copied',
      select_to_copy: 'Selected; press Ctrl+C',
      not_run_note: 'These commands are for you to copy. The console never runs them.',
      yes: 'Yes',
      no: 'No',
      p_bilibili: 'Bilibili',
      p_youtube: 'YouTube',
      p_douyin: 'Douyin',
      p_instagram: 'Instagram',
      p_x: 'X',
      cat_verified: 'Verified',
      cat_unverified: 'Submitted, not verified',
      cat_incomplete: 'Unfinished',
      cat_waiting: 'Waiting for you',
      cat_rejected: 'Rejected',
      cat_draft: 'Draft or preview',
      cat_deleted: 'Deleted',
      cat_other: 'Other state',
      headline_attention: '{n} publications need you.',
      headline_attention_one: '1 publication needs you.',
      headline_clear: 'No publication needs you.',
      headline_empty: 'Nothing has been published yet.',
      lede_counts: 'This computer holds {total} publication records: {verified} verified, {drafts} drafts or previews.',
      lede_recent: '{n} changed in the last 30 days.',
      lede_last: 'The latest verified one is “{title}” on {platform}, {when}.',
      lede_last_untitled: 'The latest verified one is on {platform}, {when}.',
      empty_lede: 'Once your first video is ready, this page shows how it is going on each platform. Two steps to start, in the command line:',
      empty_step_doctor: 'Check this computer is ready',
      empty_step_onboard: 'Sign in to the platforms you publish to',
      stop_title: 'Publishing is stopped.',
      stop_reason: 'Reason: {reason}',
      stop_clear: 'Once you have looked at the reason, only you can lift it, in the command line:',
      busy_now: 'A publish command is running now, so these records may change soon.',
      unconfirmed: '{n} other replies, messages, likes or similar actions are unconfirmed; vpub status lists them.',
      sec_platforms: 'Platforms',
      platforms_note: 'Only files on this computer are read here. Whether a sign-in still works, only a live check can tell, and a live check contacts the platform, so the console never makes one.',
      evidence_recorded: 'Sign-in on record',
      evidence_recorded_who: 'account {who}',
      evidence_recorded_when: 'verified {when}',
      evidence_saved: 'bili-cli has a saved sign-in file',
      evidence_token: 'An official API authorization is saved',
      evidence_profile_only: 'A dedicated browser profile exists, with no verified record',
      evidence_none: 'No sign-in on record',
      route: 'Route: {method}',
      live_tested: 'This route has had a live upload test',
      live_untested: 'No live upload test is on record for this route',
      live_check: 'Still signed in: unknown. Check in the command line:',
      sec_stats: 'Publishing statistics',
      stats_note: 'Counted by when each record last changed.',
      col_7: '7 days',
      col_30: '30 days',
      col_all: 'All',
      stats_empty: 'No records to count yet.',
      sec_computer: 'This computer',
      computer_ready: 'Local checks passed. Installed does not mean signed in, or that your account can publish.',
      computer_issues: 'Local checks found {n} problems:',
      computer_issues_one: 'Local checks found 1 problem:',
      fact_version: 'CrossCast version',
      fact_python: 'Python',
      fact_chrome: 'Google Chrome',
      fact_bili: 'Included bili-cli',
      fact_patchright: 'Patchright',
      fact_addon: 'Paid add-on',
      found: 'Found',
      not_found: 'Not found',
      installed: 'Installed',
      not_installed: 'Not installed',
      not_on_sale: 'Not on sale yet',
      doctor_more: 'The full local check:',
      queue_intro: 'One line for each video on each platform. Select a line to read its receipt.',
      filter_label: 'Filter',
      filter_all: 'All',
      filter_attention: 'Needs you',
      filter_verified: 'Verified',
      filter_drafts: 'Drafts',
      queue_empty: 'The queue is empty.',
      queue_empty_lede: 'Prepare a video with vpub prepare and publish it with vpub go; its progress on each platform shows up here.',
      queue_filtered_empty: 'Nothing matches this filter.',
      queue_truncated: 'Only the newest {n} are shown. Every record is in the command line:',
      unknown_video: 'No video file on record',
      untitled: 'Untitled',
      needs_you: 'Needs you',
      needs_parts: 'Needs you: {parts} not added yet',
      dismissed: 'Checked by you and taken off the list',
      slip_issuer: 'CrossCast receipt',
      d_platform: 'Platform',
      d_method: 'Route',
      d_state: 'State code',
      d_work: 'Work ID',
      d_url: 'Address',
      d_updated: 'Updated',
      d_started: 'Started',
      d_account: 'Account alias',
      d_video: 'Video file',
      d_phase: 'Stopped at',
      d_progress: 'Upload progress',
      d_pressed: 'Final press made',
      d_platform_status: 'Platform status',
      d_key: 'Record key',
      url_note: 'Addresses are shown as text; the console never opens a platform page.',
      sec_error: 'What happened',
      error_none: 'The receipt holds no error.',
      sec_left: 'Still to finish',
      left_chapters: 'Chapters',
      left_widgets: 'Widgets',
      left_collection: 'Collection',
      left_default: 'The work itself is published and verified; only these parts are not on it yet. vpub verify adds them once the platform is ready. Never upload it again.',
      sec_next: 'The safe next step',
      next_none: 'No command moves this on. Only you can look at it on the platform.',
      sec_dismiss: 'After you have checked the platform yourself',
      dismiss_note: 'You can take it off the list. The record stays, and this file is not uploaded to this platform again. It needs your explicit --person-checked in the command line.',
      unreadable: 'This record could not be read in full; vpub receipts lists it as stored.',
      close: 'Close',
      why_verified: 'The work was read back on the platform.',
      why_unverified: 'It may have reached the platform but has not been read back. Do not upload it again; check it with the command below.',
      why_incomplete: 'It stopped before it finished. The command below checks the saved state first and never submits twice.',
      why_waiting: 'It is waiting for you to finish a step on the platform’s own page.',
      why_rejected: 'The platform rejected this attempt. A retry needs fresh evidence; see the command below.',
      why_draft: 'Only a draft or preview was saved. Nothing was published.',
      why_deleted: 'The record says it was deleted.',
      why_other: 'There is no specific note for this state; see the next step below.',
      why_PREPARATION_INCOMPLETE: 'It stopped before its final press, so nothing was submitted. vpub resume picks it up and never presses twice.',
      why_SUBMITTED_UNVERIFIED: 'The final press was made, but the work has not been read back. Do not upload it again; check the original work with the command below.',
      why_UNKNOWN: 'The outcome is unknown and it may have been submitted. Do not upload it again; check it first.',
      why_IN_PROGRESS: 'This attempt has not finished, or its command stopped part way.',
      why_EXISTING_VERIFIED: 'A work already on the platform, which you linked and which was verified.',
      state_SUBMISSION_VERIFIED: 'Verified',
      state_EXISTING_VERIFIED: 'Linked and verified',
      state_AGENT_REPORTED_VERIFIED: 'Reported published by the assistant',
      state_AGENT_REPORTED_DELETED: 'Reported deleted by the assistant',
      state_SUBMITTED_UNVERIFIED: 'Submitted, not verified',
      state_UNKNOWN: 'Outcome unknown',
      state_PREPARATION_INCOMPLETE: 'Preparation incomplete',
      state_IN_PROGRESS: 'In progress',
      state_WAITING_FOR_USER: 'Waiting for you',
      state_WAITING_FOR_BROWSER: 'Waiting for the browser',
      state_BROWSER_IN_PROGRESS: 'In progress on the official page',
      state_PREVIEW_READY: 'Preview ready',
      state_DRAFT_SAVED: 'Draft saved',
      state_PLATFORM_REJECTED: 'Rejected by the platform',
      state_BROWSER_VERIFICATION_REQUIRED: 'Needs checking in the browser',
      state_DELETE_PENDING: 'Waiting to be deleted',
      composer_intro: 'Check a title, description and tags as you type, by the same rules as vpub plan. Each platform’s own counter has the last word. Nothing here is saved.',
      f_title: 'Title',
      f_description: 'Description',
      f_tags: 'Tags',
      f_tags_hint: 'separated by commas',
      f_platforms: 'Platforms',
      f_ai: 'AI-generated',
      f_ai_hint: 'X and Instagram posts end with a line that says so',
      f_language: 'Content language',
      f_x_method: 'X route',
      x_browser: 'Browser (Media Studio)',
      x_api: 'Official API (paid add-on)',
      'lang_zh-Hans': '简体中文',
      'lang_zh-Hant': '繁體中文',
      lang_en: 'English',
      lang_ja: '日本語',
      lang_und: 'Not specified',
      results_label: 'Results',
      checking: 'Checking…',
      start_typing: 'Type a title and each platform’s result shows here.',
      all_pass: 'Every chosen platform would take these words.',
      some_fail: '{n} platforms need changes.',
      some_fail_one: '1 platform needs changes.',
      no_platforms: 'Choose at least one platform.',
      pass: 'Fits',
      fail_n: '{n} to fix',
      unsafe_text: 'These words look like they hold a password, a key or sign-in data, so every platform’s plan would refuse them.',
      flag_link_or_contact: 'Holds a link or contact details. Not refused, but check you mean it to go public.',
      flag_private_path: 'Holds what looks like a folder on this computer. Not refused, but check you mean it to go public.',
      c_title_present: 'The title can’t be empty',
      c_title_length: 'Title',
      c_title_one_line: 'The title must be one line',
      c_title_angle_brackets: 'The title has < or >, which YouTube refuses',
      c_description_length: 'Description',
      c_description_characters: 'The description has a character that can’t be used',
      c_description_bytes: 'Description (UTF-8 bytes)',
      c_description_angle_brackets: 'The description has < or >, which YouTube refuses',
      c_tags_format: 'Every tag needs words, with no commas or line breaks',
      c_tags_count: 'Number of tags',
      c_tag_budget: 'Tags, all together',
      c_caption_units: 'Caption with topics (UTF-16 units)',
      c_hashtags_format: 'Hashtags take only letters, digits and underscores, with no spaces',
      c_caption_length: 'Whole post',
      c_post_weighted_length: 'X post, weighted',
      x_invalid: 'The X text has a character X doesn’t accept',
      x_remaining: '{n} left',
      x_over: '{n} over',
      x_of: 'of {limit}, estimated here',
      x_note: 'Chinese, Japanese and Korean characters and emoji count 2; a link counts 23. X’s own counter has the last word.',
      hint_at: 'Line {line}, column {column}:',
      hint_replace: 'replace',
      hint_with: 'with',
      hint_context: 'near: {context}',
      hint_remove: 'remove it, or use a look-alike such as ‹ ›',
      post_preview: 'The post that would go out',
      composer_no_save: 'Preflight only counts; it saves no plan and publishes nothing. To publish, run vpub prepare and then vpub go in the command line; they check again and ask for your yes.',
      sec_folders: 'Folders on this computer',
      folders_note: 'The console only reads these places and never changes them.',
      dir_home: 'CrossCast data',
      dir_config: 'Settings file',
      dir_ledger: 'Publication ledger',
      dir_browser_receipts: 'Browser receipts',
      dir_snapshots: 'Private video copies',
      dir_audit: 'Audit records',
      dir_bili_cli: 'bili-cli data',
      dir_profile: '{platform} browser profile',
      set_by_env: 'set by {name}',
      set_by_default: 'default place',
      exists: 'exists',
      missing: 'not created yet',
      sec_profiles: 'Dedicated browser profiles',
      profiles_note: 'Each platform signs in inside its own Chrome profile; your everyday browser’s cookies are never read.',
      sec_prefs: 'Preferences',
      prefs_note: 'Shown here only. To change them, run:',
      pref_report_language: 'Report language',
      pref_preferred_platforms: 'Usual platforms',
      pref_show_first: 'Show you before publishing',
      pref_unset: 'not set',
      pref_auto: 'automatic',
      pref_invalid: 'The settings file could not be read. vpub doctor says why; the console changed nothing.',
      sec_stop: 'Stop switch',
      stop_off: 'Not stopped.',
      stop_on: 'Stopped.',
      stop_note: 'Stopping and lifting a stop both happen in the command line. Look at the reason before lifting one.',
      sec_license: 'Pro add-on',
      license_state: 'Not on sale yet.',
      license_key: 'License key',
      license_activate: 'Activate',
      license_disabled: 'Nothing can be activated before the add-on is on sale. After that, activating it will be a command-line step you confirm yourself; the console never activates anything or goes online.',
      license_slot: 'Setting {key} in config.json:',
      license_configured: 'filled in',
      license_unset: 'empty',
      sec_console: 'This console',
      console_address: 'Address',
      console_mode: 'Mode',
      console_mode_value: 'Read-only; a new access token on every start',
      console_stop: 'Stop',
      console_stop_value: 'Press Ctrl+C in the window running vpub ui',
      time_unknown: 'time unknown'
    }
  };

  const store = {
    get(name) { try { return window.localStorage.getItem(name); } catch (error) { return null; } },
    set(name, value) { try { window.localStorage.setItem(name, value); } catch (error) { /* Private windows can refuse storage. */ } }
  };
  let lang = store.get('crosscast.lang') === 'en' ? 'en' : 'zh';
  let theme = store.get('crosscast.theme') === 'light' ? 'light' : 'dark';

  function t(key, values) {
    let text = STRINGS[lang][key];
    if (text === undefined) text = STRINGS.zh[key];
    if (text === undefined) return key;
    return values ? text.replace(/\{(\w+)\}/g, (whole, name) => (values[name] === undefined || values[name] === null ? '' : String(values[name]))) : text;
  }
  function plural(key, n, values) {
    return n === 1 && STRINGS[lang][key + '_one'] ? t(key + '_one', values) : t(key, Object.assign({ n: n }, values || {}));
  }

  // Elements are built with text nodes only, so nothing a record holds can ever become markup.
  function h(tag, props) {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(props || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (name === 'class') element.className = value;
      else if (name === 'text') element.textContent = value;
      else if (name.startsWith('on')) element.addEventListener(name.slice(2), value);
      else element.setAttribute(name, value === true ? '' : String(value));
    }
    for (let index = 2; index < arguments.length; index += 1) add(element, arguments[index]);
    return element;
  }
  function add(element, child) {
    if (child === null || child === undefined || child === false) return;
    if (Array.isArray(child)) { child.forEach((one) => add(element, one)); return; }
    element.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  function svg(path) {
    const ns = 'http://www.w3.org/2000/svg';
    const icon = document.createElementNS(ns, 'svg');
    icon.setAttribute('viewBox', '0 0 24 24');
    icon.setAttribute('aria-hidden', 'true');
    icon.setAttribute('class', 'chev');
    const line = document.createElementNS(ns, 'path');
    line.setAttribute('d', path);
    icon.append(line);
    return icon;
  }

  const PLATFORM_ICONS = {
    bilibili: [
      { tag: 'rect', x: '3.5', y: '6.5', width: '17', height: '12.5', rx: '3' },
      { tag: 'path', d: 'M8.5 3.5l2 3M15.5 3.5l-2 3M9 12.2v1.8M15 12.2v1.8' }
    ],
    youtube: [
      { tag: 'rect', x: '2.8', y: '5.5', width: '18.4', height: '13', rx: '3.5' },
      { tag: 'path', d: 'M10.2 9.4l5.1 2.6-5.1 2.6z', fill: 'currentColor', stroke: 'none' }
    ],
    douyin: [
      { tag: 'path', d: 'M14 4.5v9.8a3.6 3.6 0 1 1-2.6-3.45M14 4.5c.9 2.2 2.7 3.6 5 3.8' }
    ],
    instagram: [
      { tag: 'rect', x: '4', y: '4', width: '16', height: '16', rx: '4.5' },
      { tag: 'circle', cx: '12', cy: '12', r: '3.6' },
      { tag: 'circle', cx: '16.6', cy: '7.4', r: '1', fill: 'currentColor', stroke: 'none' }
    ],
    x: [
      { tag: 'path', d: 'M5 4.5l14 15M19 4.5l-14 15' }
    ]
  };
  function platformSvg(platform) {
    const shapes = PLATFORM_ICONS[platform];
    if (!shapes) return null;
    const ns = 'http://www.w3.org/2000/svg';
    const icon = document.createElementNS(ns, 'svg');
    icon.setAttribute('viewBox', '0 0 24 24');
    icon.setAttribute('aria-hidden', 'true');
    icon.setAttribute('fill', 'none');
    icon.setAttribute('stroke', 'currentColor');
    icon.setAttribute('stroke-width', '1.9');
    icon.setAttribute('stroke-linecap', 'round');
    icon.setAttribute('stroke-linejoin', 'round');
    shapes.forEach((spec) => {
      const node = document.createElementNS(ns, spec.tag);
      Object.entries(spec).forEach(([k, v]) => { if (k !== 'tag') node.setAttribute(k, v); });
      icon.append(node);
    });
    return icon;
  }
  function platformName(platform) { return t('p_' + platform); }
  function badge(platform) {
    return h('span', { class: 'mono-badge plat-' + platform, 'aria-hidden': 'true' }, platformSvg(platform) || MONO[platform] || '?');
  }
  function when(value) {
    if (!value) return t('time_unknown');
    const moment = new Date(value);
    if (Number.isNaN(moment.getTime())) return String(value);
    return new Intl.DateTimeFormat(lang === 'zh' ? 'zh-CN' : 'en-GB', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(moment);
  }
  function stateLabel(state, category) {
    const key = 'state_' + state;
    return STRINGS[lang][key] !== undefined ? t(key) : t('cat_' + (CATEGORIES.includes(category) ? category : 'other'));
  }
  function stateMark(state, category) {
    return h('span', { class: 'state cat-' + (CATEGORIES.includes(category) ? category : 'other') }, stateLabel(state, category));
  }

  async function copyText(text, button, code) {
    const done = (label) => {
      button.textContent = label;
      button.classList.add('done');
      window.setTimeout(() => { button.textContent = t('copy'); button.classList.remove('done'); }, 1600);
    };
    try {
      await navigator.clipboard.writeText(text);
      done(t('copied'));
    } catch (error) {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      done(t('select_to_copy'));
    }
  }
  function command(text) {
    const code = h('code', null, text);
    const button = h('button', { type: 'button', class: 'copy', 'aria-label': t('copy') + ': ' + text, onclick: () => copyText(text, button, code) }, t('copy'));
    return h('div', { class: 'cmd' }, code, button);
  }

  // Every request goes to this console only, with the token its page was served with.
  async function api(path, body) {
    const options = { method: body ? 'POST' : 'GET', headers: { 'X-CrossCast-CSRF': TOKEN }, cache: 'no-store', credentials: 'same-origin', redirect: 'error' };
    if (body) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
    const response = await fetch(path, options);
    let value = null;
    try { value = await response.json(); } catch (error) { value = null; }
    if (!response.ok || !value || !value.ok) {
      const failure = new Error('request failed');
      failure.code = (value && value.error && value.error.code) || ('http_' + response.status);
      throw failure;
    }
    return value.data;
  }

  const view = document.getElementById('view');
  const heading = document.getElementById('view-title');
  const cache = {};
  let active = null;
  let loadSerial = 0;

  function current() {
    const found = /^#\/(\w+)/.exec(window.location.hash);
    return found && VIEWS.includes(found[1]) ? found[1] : 'dashboard';
  }
  function setView(...children) {
    view.replaceChildren(...children.flat().filter(Boolean));
    view.setAttribute('aria-busy', 'false');
  }
  function failureView(error) {
    if (error && error.code === 'bad_token') {
      return h('div', { class: 'banner' }, h('p', null, h('strong', null, t('stale_page'))),
        h('p', null, h('button', { type: 'button', class: 'primary', onclick: () => window.location.reload() }, t('reload'))));
    }
    return h('p', { class: 'failure', role: 'alert' }, t('load_failed', { code: (error && error.code) || 'error' }));
  }

  // A view shows what it last read at once, then reads again when it is opened or refreshed.
  async function load(name, fresh) {
    const serial = ++loadSerial;
    const path = { dashboard: '/api/dashboard', queue: '/api/queue', settings: '/api/settings' }[name];
    if (!path) { RENDER[name](); return; }
    if (cache[name]) RENDER[name](cache[name]);
    else setView(h('p', { class: 'loading' }, t('loading')));
    if (cache[name] && !fresh) return;
    view.setAttribute('aria-busy', 'true');
    try {
      const data = await api(path);
      cache[name] = data;
      if (serial === loadSerial && active === name) RENDER[name](data);
    } catch (error) {
      if (serial === loadSerial && active === name) setView(failureView(error));
    }
  }

  function applyTheme() {
    document.documentElement.setAttribute('data-theme', theme);
    const button = document.getElementById('theme');
    if (button) {
      const label = theme === 'dark' ? t('theme_to_light') : t('theme_to_dark');
      button.setAttribute('aria-label', label);
      button.setAttribute('title', label);
    }
  }

  function translateStatic() {
    document.documentElement.lang = lang === 'zh' ? 'zh-Hans' : 'en';
    document.querySelectorAll('[data-i18n]').forEach((element) => { element.textContent = t(element.getAttribute('data-i18n')); });
    document.querySelectorAll('[data-i18n-aria]').forEach((element) => { element.setAttribute('aria-label', t(element.getAttribute('data-i18n-aria'))); });
    const toggle = document.getElementById('lang');
    toggle.textContent = t('lang_button');
    toggle.setAttribute('aria-label', t('lang_button_label'));
    toggle.setAttribute('lang', lang === 'zh' ? 'en' : 'zh-Hans');
    applyTheme();
  }

  function route(focus) {
    const name = current();
    const changed = active !== name;
    active = name;
    document.querySelectorAll('.tabs a[data-view]').forEach((link) => {
      if (link.getAttribute('data-view') === name) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    heading.textContent = t('view_' + name);
    document.title = t('view_' + name) + ' – ' + t('title_suffix');
    load(name, changed);
    if (focus && changed) heading.focus({ preventScroll: true });
  }

  /* ---------- Overview ---------- */

  function evidenceLine(sign) {
    const kind = sign && sign.evidence;
    if (kind === 'recorded') {
      const parts = [];
      if (sign.identity) parts.push(t('evidence_recorded_who', { who: sign.identity }));
      if (sign.verified_at) parts.push(t('evidence_recorded_when', { when: when(sign.verified_at) }));
      return [h('span', { class: 'what' }, t('evidence_recorded')), parts.length ? h('span', { class: 'sub' }, parts.join(lang === 'zh' ? '，' : ', ')) : null];
    }
    const key = { saved: 'evidence_saved', token: 'evidence_token', profile_only: 'evidence_profile_only' }[kind] || 'evidence_none';
    return [h('span', { class: 'what' + (key === 'evidence_none' ? ' none' : '') }, t(key))];
  }

  function platformRows(platforms) {
    return h('ul', { class: 'ledger' }, platforms.map((item) => h('li', { class: 'prow', 'data-platform': item.platform },
      h('div', { class: 'pname' }, badge(item.platform),
        h('div', null, platformName(item.platform), h('small', null, t('route', { method: item.default_method || '?' })))),
      h('div', { class: 'evidence' }, evidenceLine(item.sign_in),
        h('span', { class: 'sub' }, item.live_upload_verified ? t('live_tested') : t('live_untested'))),
      h('div', { class: 'live' }, t('live_check'), command(item.sign_in.live_check)))));
  }

  function tallyTable(stats) {
    const shown = CATEGORIES.filter((name) => stats.all_time[name] > 0);
    const cells = [h('div', { class: 'head' }), h('div', { class: 'head num' }, t('col_7')), h('div', { class: 'head num' }, t('col_30')), h('div', { class: 'head num' }, t('col_all'))];
    shown.forEach((name) => {
      cells.push(h('div', null, stateMark('', name)));
      [stats.last_7_days[name], stats.last_30_days[name], stats.all_time[name]].forEach((count) => {
        cells.push(h('div', { class: 'count' + (count ? '' : ' zero') }, String(count)));
      });
    });
    return h('div', { class: 'tally', role: 'table', 'aria-label': t('sec_stats') }, cells);
  }

  function kpiCard(label, value, tone) {
    return h('div', { class: 'kpi-card' + (tone ? ' ' + tone : '') },
      h('span', { class: 'kpi-label' }, label),
      h('span', { class: 'kpi-val' }, String(value)));
  }

  function renderDashboard(data) {
    const stats = data.statistics;
    const children = [];
    let headline;
    if (!stats.total) headline = t('headline_empty');
    else if (stats.attention) headline = plural('headline_attention', stats.attention);
    else headline = t('headline_clear');
    const heroParts = [h('h2', { class: 'headline' }, headline)];
    if (stats.total) {
      const lede = [t('lede_counts', { total: stats.total, verified: stats.all_time.verified, drafts: stats.all_time.draft })];
      const recent = CATEGORIES.reduce((sum, name) => sum + stats.last_30_days[name], 0);
      lede.push(t('lede_recent', { n: recent }));
      if (stats.last_verified) {
        lede.push(stats.last_verified.title
          ? t('lede_last', { platform: platformName(stats.last_verified.platform), title: stats.last_verified.title, when: when(stats.last_verified.at) })
          : t('lede_last_untitled', { platform: platformName(stats.last_verified.platform), when: when(stats.last_verified.at) }));
      }
      heroParts.push(h('p', { class: 'lede' }, lede.join(lang === 'zh' ? '' : ' ')));
    }
    const signedCount = (data.platforms || []).filter((item) => item.sign_in && item.sign_in.evidence && item.sign_in.evidence !== 'none').length;
    heroParts.push(h('div', { class: 'kpi-grid' },
      kpiCard(t('kpi_total'), stats.total, stats.total ? '' : 'kpi-zero'),
      kpiCard(t('kpi_verified'), stats.all_time.verified, stats.all_time.verified ? 'kpi-ok' : 'kpi-zero'),
      kpiCard(t('kpi_attention'), stats.attention, stats.attention ? 'kpi-warn' : 'kpi-zero'),
      kpiCard(t('kpi_signed_in'), signedCount + ' / ' + (data.platforms || []).length, signedCount ? 'kpi-accent' : 'kpi-zero')));
    children.push(h('div', { class: 'hero-panel' }, heroParts));
    if (data.stop && data.stop.active) {
      children.push(h('div', { class: 'banner', role: 'status' },
        h('p', null, h('strong', null, t('stop_title')), ' ', data.stop.reason ? t('stop_reason', { reason: data.stop.reason }) : ''),
        h('p', null, t('stop_clear')), command('vpub stop --clear')));
    }
    if (data.workspace_busy) children.push(h('div', { class: 'banner info' }, h('p', null, t('busy_now'))));
    if (data.unconfirmed_actions) children.push(h('div', { class: 'banner info' }, h('p', null, t('unconfirmed', { n: data.unconfirmed_actions })), command('vpub status')));
    if (!stats.total) {
      children.push(h('div', { class: 'empty' }, h('p', null, t('empty_lede')),
        h('ol', { class: 'steps' },
          h('li', null, h('span', null, t('empty_step_doctor')), command('vpub doctor')),
          h('li', null, h('span', null, t('empty_step_onboard')), command('vpub onboard --platforms bilibili,youtube')))));
    }
    children.push(h('section', { class: 'section', 'aria-labelledby': 'sec-platforms' },
      h('h2', { id: 'sec-platforms' }, t('sec_platforms')), h('p', { class: 'note' }, t('platforms_note')), platformRows(data.platforms)));
    children.push(h('section', { class: 'section', 'aria-labelledby': 'sec-stats' },
      h('h2', { id: 'sec-stats' }, t('sec_stats'), h('span', { class: 'note' }, t('stats_note'))),
      stats.total ? tallyTable(stats) : h('p', { class: 'note' }, t('stats_empty'))));
    const computer = data.computer || {};
    const issues = computer.issues || [];
    children.push(h('section', { class: 'section', 'aria-labelledby': 'sec-computer' },
      h('h2', { id: 'sec-computer' }, t('sec_computer')),
      h('dl', { class: 'facts' },
        fact(t('fact_version'), data.version),
        fact(t('fact_python'), computer.python || '?'),
        fact(t('fact_chrome'), computer.google_chrome ? t('found') : t('not_found')),
        fact(t('fact_bili'), computer.bili_cli_version || t('not_found')),
        fact(t('fact_patchright'), (computer.dependencies || {}).patchright ? t('installed') : t('not_installed')),
        fact(t('fact_addon'), data.paid_api_addon.installed ? t('installed') : t('not_on_sale'))),
      issues.length
        ? h('div', { class: 'banner' }, h('p', null, h('strong', null, plural('computer_issues', issues.length))),
          issues.map((issue) => [h('p', null, issue.message), issue.fix && /^vpub /.test(issue.fix) ? command(issue.fix) : h('p', { class: 'note' }, issue.fix || '')]))
        : h('p', { class: 'note' }, t('computer_ready')),
      h('p', { class: 'note' }, t('doctor_more')), command('vpub doctor')));
    setView(children);
  }
  function fact(name, value) { return h('div', null, h('dt', null, name), h('dd', null, value)); }

  /* ---------- Release queue ---------- */

  let filter = 'all';
  const FILTERS = {
    all: () => true,
    attention: (item) => item.attention,
    verified: (item) => item.category === 'verified',
    drafts: (item) => item.category === 'draft'
  };

  function renderQueue(data) {
    const children = [h('p', { class: 'lede' }, t('queue_intro'))];
    const everything = data.videos.flatMap((video) => video.attempts);
    if (!everything.length) {
      children.push(h('div', { class: 'empty' }, h('h2', null, t('queue_empty')), h('p', null, t('queue_empty_lede')),
        h('ol', { class: 'steps' }, h('li', null, h('span', null, t('empty_step_doctor')), command('vpub doctor')),
          h('li', null, h('span', null, 'vpub prepare'), command('vpub prepare --help')))));
      setView(children);
      return;
    }
    const seg = h('div', { class: 'seg', role: 'group', 'aria-label': t('filter_label') }, Object.keys(FILTERS).map((name) => {
      const count = everything.filter(FILTERS[name]).length;
      return h('button', { type: 'button', 'aria-pressed': filter === name ? 'true' : 'false', 'data-filter': name,
        onclick: () => { filter = name; renderQueue(data); const again = view.querySelector('[data-filter="' + name + '"]'); if (again) again.focus(); } },
        t('filter_' + name), h('span', { class: 'num' }, String(count)));
    }));
    children.push(h('div', { class: 'toolbar' }, seg, h('span', { class: 'note' }, t('not_run_note'))));
    let shown = 0;
    data.videos.forEach((video) => {
      const attempts = video.attempts.filter(FILTERS[filter]);
      if (!attempts.length) return;
      shown += attempts.length;
      children.push(h('section', { class: 'video' },
        h('div', { class: 'video-head' }, h('h2', null, video.title || t('untitled')), h('span', { class: 'file' }, video.video || t('unknown_video'))),
        attempts.map((item) => attemptRow(item))));
    });
    if (!shown) children.push(h('p', { class: 'note empty' }, t('queue_filtered_empty')));
    if (data.truncated) children.push(h('p', { class: 'note section' }, t('queue_truncated', { n: data.total })), command('vpub receipts'));
    setView(children);
  }

  // A verified publication can still need the person: name the parts it lacks, so the row says why without opening the slip.
  function partNames(left, inSentence) {
    const names = left.parts.map((part) => t('left_' + part)).join(lang === 'zh' ? '、' : ', ');
    return inSentence && lang === 'en' ? names.toLowerCase() : names;
  }

  function attemptRow(item) {
    const row = h('button', { type: 'button', class: 'attempt' + (item.attention ? ' attention' : ''), 'data-key': item.key, 'data-state': item.state,
      'aria-haspopup': 'dialog' },
      h('span', { class: 'platform' }, badge(item.platform), platformName(item.platform)),
      h('span', { class: 'what' }, stateMark(item.state, item.category), h('span', { class: 'code' }, item.state),
        item.attention ? h('span', { class: 'flag' }, item.left ? t('needs_parts', { parts: partNames(item.left, true) }) : t('needs_you')) : null,
        item.dismissed ? h('span', { class: 'code' }, t('dismissed')) : null),
      h('span', { class: 'when' }, when(item.updated_at)),
      svg('M9 6l6 6-6 6'));
    row.addEventListener('click', () => openReceipt(item, row));
    return row;
  }

  /* ---------- The receipt slip ---------- */

  const dialog = document.getElementById('receipt');
  const slip = document.getElementById('receipt-body');
  let opener = null;

  function line(name, value, code) {
    if (value === null || value === undefined || value === '') return null;
    return h('div', { class: 'line' }, h('dt', null, name), h('dd', { class: code ? 'code' : null }, value));
  }

  function openReceipt(item, trigger) {
    opener = trigger;
    const why = STRINGS[lang]['why_' + item.state] !== undefined ? t('why_' + item.state) : t('why_' + (CATEGORIES.includes(item.category) ? item.category : 'other'));
    const progress = item.progress || {};
    const blocks = [
      h('div', { class: 'slip-head' }, h('span', { class: 'issuer' }, t('slip_issuer')),
        h('span', { class: 'stamp cat-' + item.category }, stateLabel(item.state, item.category))),
      h('h2', { id: 'receipt-title' }, item.title || t('untitled')),
      h('p', { class: 'why' }, why),
      item.unreadable ? h('p', { class: 'note' }, t('unreadable')) : null,
      h('hr', { class: 'tear' }),
      h('dl', { class: 'lines' },
        line(t('d_platform'), platformName(item.platform)),
        line(t('d_method'), item.method),
        line(t('d_state'), item.state, true),
        line(t('d_platform_status'), item.platform_status, true),
        line(t('d_work'), item.id, true),
        line(t('d_video'), item.video),
        line(t('d_account'), item.account),
        line(t('d_started'), item.started_at ? when(item.started_at) : null),
        line(t('d_updated'), when(item.updated_at)),
        line(t('d_phase'), progress.phase, true),
        line(t('d_progress'), typeof progress.percent === 'number' ? progress.percent + '%' : null),
        line(t('d_pressed'), typeof item.final_submit_attempted === 'boolean' ? (item.final_submit_attempted ? t('yes') : t('no')) : null))
    ];
    if (item.url) blocks.push(h('div', { class: 'block' }, h('h3', null, t('d_url')), h('p', { class: 'key' }, item.url), h('p', { class: 'note' }, t('url_note'))));
    blocks.push(h('div', { class: 'block' }, h('h3', null, t('sec_error')),
      item.error
        ? [h('p', { class: 'err-code' }, item.error.code || '?'), item.error.message ? h('p', null, item.error.message) : null]
        : h('p', { class: 'note' }, t('error_none')),
      item.hint ? h('p', { class: 'note' }, item.hint) : null));
    if (item.left) {
      blocks.push(h('div', { class: 'block' }, h('h3', null, t('sec_left')),
        h('p', null, partNames(item.left)),
        h('p', { class: 'note' }, item.left.note || t('left_default'))));
    }
    blocks.push(h('hr', { class: 'tear' }));
    blocks.push(h('div', { class: 'block' }, h('h3', null, t('sec_next')),
      item.next_command ? command(item.next_command) : h('p', null, t('next_none')),
      item.note ? h('p', { class: 'note' }, item.note) : null));
    if (item.after_checking_by_hand) {
      blocks.push(h('div', { class: 'block' }, h('h3', null, t('sec_dismiss')), command(item.after_checking_by_hand), h('p', { class: 'note' }, t('dismiss_note'))));
    }
    blocks.push(h('div', { class: 'block' }, h('h3', null, t('d_key')), h('p', { class: 'key' }, item.key)));
    blocks.push(h('p', { class: 'note block' }, t('not_run_note')));
    slip.replaceChildren(...blocks.filter(Boolean));
    if (!dialog.open) {
      if (trigger && document.activeElement !== trigger) trigger.focus({ preventScroll: true });
      dialog.showModal();
    }
    document.getElementById('receipt-close').focus({ preventScroll: true });
    dialog.querySelector('.slip-paper').scrollTop = 0;
  }
  document.getElementById('receipt-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => {
    const target = opener;
    opener = null;
    if (target && document.body.contains(target)) {
      const current = document.activeElement;
      if (!current || current === document.body || current === document.documentElement || dialog.contains(current)) {
        target.focus();
      }
    }
  });

  /* ---------- Preflight composer ---------- */

  const draft = { title: '', description: '', tags: '', platforms: PLATFORMS.slice(), ai_generated: true, content_language: 'zh-Hans', x_method: 'browser' };
  let lastResult = null;
  let checking = false;
  let checkSerial = 0;
  let timer = null;

  function renderComposer() {
    const results = h('div', { class: 'results', id: 'results', role: 'region', 'aria-label': t('results_label') });
    const field = (id, label, control, hint) => h('div', { class: 'field' }, h('label', { for: id }, label, hint ? h('span', { class: 'hint' }, ' ' + hint) : null), control);
    const changed = (name, value) => { draft[name] = value; schedule(); };
    const form = h('form', { class: 'form', onsubmit: (event) => event.preventDefault(), 'aria-label': t('view_composer') },
      field('c-title', t('f_title'), h('input', { type: 'text', id: 'c-title', name: 'title', value: draft.title, autocomplete: 'off', spellcheck: 'false',
        oninput: (event) => changed('title', event.target.value) })),
      field('c-description', t('f_description'), (() => {
        const area = h('textarea', { id: 'c-description', name: 'description', rows: '7', oninput: (event) => changed('description', event.target.value) });
        area.value = draft.description;
        return area;
      })()),
      field('c-tags', t('f_tags'), h('input', { type: 'text', id: 'c-tags', name: 'tags', value: draft.tags, autocomplete: 'off',
        oninput: (event) => changed('tags', event.target.value) }), t('f_tags_hint')),
      h('fieldset', { class: 'field choices-set' }, h('legend', { class: 'label' }, t('f_platforms')),
        h('div', { class: 'choices' }, PLATFORMS.map((platform) => h('label', null,
          h('input', { type: 'checkbox', name: 'platform', value: platform, checked: draft.platforms.includes(platform),
            onchange: (event) => {
              draft.platforms = PLATFORMS.filter((name) => (name === platform ? event.target.checked : draft.platforms.includes(name)));
              schedule(0);
            } }), platformName(platform))))),
      h('div', { class: 'pair' },
        field('c-language', t('f_language'), h('select', { id: 'c-language', name: 'content_language', onchange: (event) => { changed('content_language', event.target.value); } },
          LANGUAGES.map((code) => h('option', { value: code, selected: draft.content_language === code }, t('lang_' + code))))),
        field('c-x', t('f_x_method'), h('select', { id: 'c-x', name: 'x_method', onchange: (event) => { changed('x_method', event.target.value); } },
          h('option', { value: 'browser', selected: draft.x_method === 'browser' }, t('x_browser')),
          h('option', { value: 'api', selected: draft.x_method === 'api' }, t('x_api'))))),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', id: 'c-ai', name: 'ai_generated', checked: draft.ai_generated,
        onchange: (event) => { draft.ai_generated = event.target.checked; schedule(0); } }), t('f_ai'), h('span', { class: 'hint' }, t('f_ai_hint'))),
      h('p', { class: 'note' }, t('composer_no_save')));
    setView(h('p', { class: 'lede' }, t('composer_intro')), h('div', { class: 'compose' }, form, results));
    showResults();
    if (draft.title || draft.description || draft.tags) schedule(0);
  }

  function schedule(delay) {
    window.clearTimeout(timer);
    timer = window.setTimeout(runCheck, delay === undefined ? 250 : delay);
  }

  async function runCheck() {
    const serial = ++checkSerial;
    checking = true;
    showResults();
    try {
      const result = await api('/api/preflight', {
        title: draft.title, description: draft.description, tags: draft.tags, platforms: draft.platforms,
        ai_generated: draft.ai_generated, content_language: draft.content_language, x_method: draft.x_method
      });
      if (serial !== checkSerial) return;
      lastResult = result;
    } catch (error) {
      if (serial !== checkSerial) return;
      lastResult = { failed: error };
    }
    checking = false;
    showResults();
  }

  function meter(item) {
    const ratio = item.limit ? Math.min(1, item.count / item.limit) : 0;
    const fill = h('i');
    fill.style.setProperty('--fill', String(ratio));
    const cls = !item.ok ? ' bad' : (ratio >= 0.85 ? ' warn' : '');
    return h('div', { class: 'meter' + cls, 'data-check': item.id },
      h('span', { class: 'label' }, t('c_' + item.id)),
      h('span', { class: 'count' }, item.count + ' / ' + item.limit + (item.id === 'tags_count' ? ' (1–10)' : '')),
      h('span', { class: 'bar', 'aria-hidden': 'true' }, fill));
  }

  // An arrow or a comparison is suggested as one character for the whole sequence, so that sequence is what the hint shows.
  // A lone bracket has no one-character twin (its suggestion is empty), so the advice is to remove it or use a look-alike.
  const SEQUENCES = { '→': '->', '←': '<-', '↔': '<->', '⇔': '<=>', '⇒': '=>', '⇐': '<==', '≤': '<=', '≥': '>=' };
  function hints(item) {
    return h('ul', { class: 'hint-list' }, item.hints.map((hint) => h('li', { 'data-suggestion': hint.suggestion },
      t('hint_at', { line: hint.line, column: hint.column }), ' ',
      ...(hint.suggestion
        ? [t('hint_replace'), ' ', h('span', { class: 'swap' }, SEQUENCES[hint.suggestion] || hint.char), ' ', t('hint_with'), ' ',
          h('span', { class: 'swap' }, hint.suggestion)]
        : [h('span', { class: 'swap' }, hint.char), ' ', t('hint_remove')]),
      h('span', { class: 'detail' }, t('hint_context', { context: hint.context })))));
  }

  function platformCard(platform, result) {
    const failing = result.checks.filter((item) => !item.ok);
    const meters = result.checks.filter((item) => typeof item.count === 'number' && typeof item.limit === 'number' && item.id !== 'post_weighted_length');
    // Counts that don't fit show red in their own meter, and X's in its counter; the rest are listed by name.
    const problems = failing.filter((item) => item.id !== 'post_weighted_length' && typeof item.count !== 'number');
    const card = h('article', { class: 'pcard', 'data-platform': platform },
      h('header', null, h('span', { class: 'pname' }, badge(platform), platformName(platform)),
        h('span', { class: 'status ' + (result.ok ? 'ok' : 'bad') }, result.ok ? t('pass') : t('fail_n', { n: failing.length }))));
    const weighted = result.checks.find((item) => item.id === 'post_weighted_length');
    if (weighted) {
      if (weighted.error) {
        card.append(h('p', { class: 'problem' }, t('x_invalid')));
      } else {
        const overflow = weighted.overflow || { over: Math.max(0, weighted.count - weighted.limit), remaining: Math.max(0, weighted.limit - weighted.count) };
        card.append(h('div', { class: 'counter', 'data-check': 'x-remaining' },
          h('span', { class: 'big' + (overflow.over > 0 ? ' bad' : '') }, overflow.over > 0 ? t('x_over', { n: overflow.over }) : t('x_remaining', { n: overflow.remaining })),
          h('span', { class: 'note' }, t('x_of', { limit: weighted.limit }))));
        card.append(h('p', { class: 'note' }, t('x_note')));
      }
    }
    card.append(h('div', { class: 'meters' }, meters.map(meter)));
    if (problems.length) {
      card.append(h('div', { class: 'problems' }, problems.map((item) => h('div', { class: 'problem', 'data-check': item.id },
        t('c_' + item.id), item.hints && item.hints.length ? hints(item) : null))));
    }
    if (result.post_text) card.append(h('details', null, h('summary', null, t('post_preview')), h('div', { class: 'post' }, result.post_text)));
    return card;
  }

  function showResults() {
    const box = document.getElementById('results');
    if (!box) return;
    const parts = [];
    if (!draft.platforms.length) {
      parts.push(h('p', { class: 'verdict bad' }, t('no_platforms')));
    } else if (!lastResult && !checking) {
      parts.push(h('p', { class: 'note' }, t('start_typing')));
    } else if (lastResult && lastResult.failed) {
      parts.push(failureView(lastResult.failed));
    } else if (lastResult) {
      const failing = Object.values(lastResult.platforms).filter((item) => !item.ok).length;
      parts.push(h('p', { class: 'verdict ' + (lastResult.ok ? 'ok' : 'bad'), 'data-verdict': lastResult.ok ? 'ok' : 'bad', role: 'status' },
        lastResult.ok ? t('all_pass') : (failing ? plural('some_fail', failing) : t('unsafe_text'))));
      if (lastResult.unsafe_text && failing) parts.push(h('p', { class: 'problem' }, t('unsafe_text')));
      if (lastResult.flags && lastResult.flags.length) parts.push(h('ul', { class: 'flags' }, lastResult.flags.map((flag) => h('li', null, t('flag_' + flag)))));
      PLATFORMS.filter((platform) => lastResult.platforms[platform]).forEach((platform) => parts.push(platformCard(platform, lastResult.platforms[platform])));
    }
    if (checking) parts.push(h('p', { class: 'note', 'data-checking': 'true' }, t('checking')));
    box.replaceChildren(...parts);
  }

  /* ---------- Settings ---------- */

  function renderSettings(data) {
    const folderRow = (item, label) => h('li', null,
      h('div', { class: 'top' }, h('span', { class: 'name' }, label),
        h('span', { class: 'tag' + (item.exists ? ' yes' : '') }, (item.exists ? t('exists') : t('missing')) +
          (item.set_by ? (lang === 'zh' ? '，' : ', ') + (item.set_by === 'default' ? t('set_by_default') : t('set_by_env', { name: item.set_by })) : ''))),
      h('span', { class: 'path' }, item.path));
    const prefs = data.preferences || {};
    const prefValue = (value, kind) => {
      if (value === null || value === undefined) return t('pref_unset');
      if (kind === 'language') return value === 'auto' ? t('pref_auto') : value;
      if (kind === 'platforms') return value.map(platformName).join(lang === 'zh' ? '、' : ', ');
      return value ? t('yes') : t('no');
    };
    const license = data.license || {};
    const children = [
      h('section', { class: 'section first', 'aria-labelledby': 'sec-folders' }, h('h2', { id: 'sec-folders' }, t('sec_folders')),
        h('p', { class: 'note' }, t('folders_note')),
        h('ul', { class: 'dirs' }, data.folders.map((item) => folderRow(item, t('dir_' + item.id) + (item.id === 'home' ? ' (VPUB_HOME)' : item.id === 'bili_cli' ? ' (BILI_CLI_HOME)' : ''))))),
      h('section', { class: 'section', 'aria-labelledby': 'sec-profiles' }, h('h2', { id: 'sec-profiles' }, t('sec_profiles')),
        h('p', { class: 'note' }, t('profiles_note')),
        h('ul', { class: 'dirs' }, data.browser_profiles.map((item) => folderRow(item, t('dir_profile', { platform: platformName(item.platform) }))))),
      h('section', { class: 'section', 'aria-labelledby': 'sec-prefs' }, h('h2', { id: 'sec-prefs' }, t('sec_prefs')),
        prefs.error ? h('p', { class: 'failure' }, t('pref_invalid')) : h('dl', { class: 'facts' },
          fact(t('pref_report_language'), prefValue(prefs.report_language, 'language')),
          fact(t('pref_preferred_platforms'), prefValue(prefs.preferred_platforms, 'platforms')),
          fact(t('pref_show_first'), prefValue(prefs.show_first, 'bool'))),
        h('p', { class: 'note' }, t('prefs_note')), command('vpub preferences --help')),
      h('section', { class: 'section', 'aria-labelledby': 'sec-stop' }, h('h2', { id: 'sec-stop' }, t('sec_stop')),
        data.stop && data.stop.active
          ? h('div', { class: 'banner' }, h('p', null, h('strong', null, t('stop_on')), ' ', data.stop.reason ? t('stop_reason', { reason: data.stop.reason }) : ''), command('vpub stop --clear'))
          : h('p', null, t('stop_off')),
        h('p', { class: 'note' }, t('stop_note'))),
      h('section', { class: 'section', 'aria-labelledby': 'sec-license' }, h('h2', { id: 'sec-license' }, t('sec_license')),
        h('div', { class: 'license' },
          h('p', { class: 'state-line' }, t('license_state')),
          h('div', { class: 'row' },
            h('label', { class: 'hint', for: 'license-key' }, t('license_key')),
            h('input', { type: 'text', id: 'license-key', disabled: true, placeholder: t('not_on_sale'), 'aria-describedby': 'license-why' }),
            h('button', { type: 'button', class: 'primary', disabled: true, 'aria-describedby': 'license-why' }, t('license_activate'))),
          h('p', { class: 'note', id: 'license-why' }, t('license_disabled')),
          h('p', { class: 'note' }, t('license_slot', { key: license.config_key || 'pro_license' }), ' ',
            h('span', { class: 'inline-cmd' }, license.configured ? t('license_configured') : t('license_unset'))))),
      h('section', { class: 'section', 'aria-labelledby': 'sec-console' }, h('h2', { id: 'sec-console' }, t('sec_console')),
        h('dl', { class: 'facts' },
          fact(t('console_address'), window.location.origin),
          fact(t('console_mode'), t('console_mode_value')),
          fact(t('console_stop'), t('console_stop_value'))))
    ];
    setView(children);
  }

  const RENDER = { dashboard: renderDashboard, queue: renderQueue, composer: renderComposer, settings: renderSettings };

  document.getElementById('theme').addEventListener('click', () => {
    theme = theme === 'dark' ? 'light' : 'dark';
    store.set('crosscast.theme', theme);
    applyTheme();
  });
  document.getElementById('lang').addEventListener('click', () => {
    lang = lang === 'zh' ? 'en' : 'zh';
    store.set('crosscast.lang', lang);
    translateStatic();
    heading.textContent = t('view_' + active);
    document.title = t('view_' + active) + ' – ' + t('title_suffix');
    if (active === 'composer') renderComposer();
    else if (cache[active]) RENDER[active](cache[active]);
  });
  document.getElementById('refresh').addEventListener('click', () => {
    if (active === 'composer') { schedule(0); return; }
    load(active, true);
  });
  document.addEventListener('keydown', (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey || dialog.open) return;
    const tag = event.target && event.target.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (event.target && event.target.isContentEditable)) return;
    if (event.key >= '1' && event.key <= '4') {
      const targetView = VIEWS[Number(event.key) - 1];
      if (targetView && targetView !== active) window.location.hash = '#/' + targetView;
    } else if (event.key === 'r' || event.key === 'R') {
      document.getElementById('refresh').click();
    }
  });
  document.querySelector('.skip').addEventListener('click', (event) => {
    event.preventDefault();
    document.getElementById('main').focus();
  });
  window.addEventListener('hashchange', () => route(true));
  translateStatic();
  route(false);
})();
