"""Generate src/chrome/icons.css from the icon mapping tables below.

What it generates
  One CSS file that gives Zen/Firefox menu items and toolbar buttons their
  icons. Each rule points at a PNG in an `icons/` folder next to the CSS
  (`url("icons/<name>.png")`); the PNGs come from the active icon pack
  (src/icons/<pack>/), which install.sh tints and copies there. The icon
  size is `var(--zm-icon-size)`, defined in palette.css (not here).

Mapping tables (edit these, then re-run)
  FILES    icon file name -> upstream search term (documentation only; also
           used to check that every referenced name is a known icon).
  MENU     right-click menu items (page, tab, sidebar, Zen space/folder menus):
           element id (or a full CSS selector) -> icon file name. Emits
           `--menuitem-icon` and `> .menu-icon { content }` rules.
  BUTTONS  toolbar-style buttons (3-dot menu, sidebar, site panel, ...):
           element id (or selector) -> icon file name. Emits
           `list-style-image` rules.
  A key that starts with one of `[ : . #` or contains a space/bracket is used
  as a selector verbatim; anything else is treated as an element id.

How to run (from the zen-material folder)
  python3 tools/gen_icons_css.py [--out PATH]
  Default output: src/chrome/icons.css (resolved relative to this script).
"""
import argparse
import os

_ap = argparse.ArgumentParser(description="Generate icons.css")
_ap.add_argument("--out", default=os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "src", "chrome", "icons.css"),
    help="output CSS path (default: ../src/chrome/icons.css next to this script)")
out = os.path.normpath(_ap.parse_args().out)

# file -> Icons8 Plumpy search term
FILES = {
 "new-tab":"Add Tab", "new-window":"Browser Window", "private":"Incognito",
 "history":"Time Machine", "bookmark":"Bookmark", "tab-groups":"Stack",
 "download":"Download", "password":"Key", "extensions":"Puzzle",
 "print":"Print", "save":"Save", "translate":"Translation", "search":"Search",
 "zoom":"Zoom In", "minus":"Minus", "plus":"Plus Math", "fullscreen":"Full Screen",
 "settings":"Settings", "more":"More", "help":"Help", "quit":"Shutdown",
 "back":"Back", "forward":"Forward", "reload":"Refresh", "close":"Multiply",
 "split":"Split Screen", "container":"Box", "link":"Link", "email":"Email",
 "phone":"Phone", "send":"Sent", "play":"Play", "pause":"Pause", "mute":"Mute",
 "volume":"Speaker", "repeat":"Repeat", "pip":"Picture in Picture",
 "open":"External Link", "copy":"Copy", "text-scan":"Text Recognition",
 "info":"Info", "undo":"Undo", "redo":"Redo", "cut":"Cut", "paste":"Paste",
 "delete":"Trash", "select-all":"Select All", "screenshot":"Screenshot",
 "code":"Code", "inspect":"Inspection", "folder":"Folder",
 "essentials":"Star", "rename":"Edit", "emoji":"Happy", "pin":"Pin",
 "unpin":"Unpin", "sleep":"Sleep", "duplicate":"Duplicate", "move":"Move",
 "share":"Share", "sidebar":"Sidebar", "tune":"Slider",
 "folder-plus":"Add Folder", "palette":"Paint Palette", "user":"User", "arrow-up":"Up",
 "arrow-down":"Down", "speed":"Speedometer", "list":"List", "brush":"Brush",
 "mobile":"Smartphone", "eyedropper":"Color Dropper", "chat":"Chat", "wrench":"Wrench",
 "flag":"Flag", "shield":"Shield", "chevron-right":"Forward", "chevron-down":"Expand Arrow",
 "heart":"Heart", "magic":"Magic Wand", "spaces":"Grid", "media":"Images", "route":"Signpost",
 "warning":"Warning", "reader":"Book", "devices":"Devices", "terminal":"Console",
 "eye":"Eye", "qr":"QR Code", "dice":"Dice", "swap":"Swap", "glance":"Open in Popup",
}

# Right-click menus (page + tab): id -> file
MENU = {
 # page navigation row
 "context-back":"back","context-forward":"forward","context-reload":"reload",
 "context-stop":"close","context-bookmarkpage":"bookmark",
 # links
 "context-openlinkintab":"new-tab","context-openlink":"new-window",
 "context-openlinkprivate":"private","context-openlinkinsplitview":"split",
 "context-openlinkinusercontext-menu":"container","context-bookmarklink":"bookmark",
 "context-savelink":"save","context-copylink":"link","context-stripOnShareLink":"link",
 "context-copyemail":"email","context-copyphone":"phone",
 "context-sendlinktodevice":"send","context-sendpagetodevice":"send",
 # media
 "context-media-play":"play","context-media-pause":"pause","context-media-mute":"mute",
 "context-media-unmute":"volume","context-media-loop":"repeat",
 "context-video-pictureinpicture":"pip","context-video-fullscreen":"fullscreen",
 "context-viewvideo":"open","context-savevideo":"save","context-saveaudio":"save",
 "context-video-saveimage":"save","context-copyvideourl":"link","context-copyaudiourl":"link",
 # images
 "context-reloadimage":"reload","context-viewimage":"open","context-saveimage":"save",
 "context-copyimage-contents":"copy","context-copyimage":"link",
 "context-imagetext":"text-scan","context-viewimageinfo":"info",
 # page / editing
 "context-savepage":"save","context-undo":"undo","context-redo":"redo",
 "context-cut":"cut","context-copy":"copy","context-paste":"paste",
 "context-paste-no-formatting":"paste","context-delete":"delete",
 "context-selectall":"select-all","context-take-screenshot":"screenshot",
 "context-searchselect":"search","context-searchselect-private":"private",
 "context-translate-selection":"translate","context-print-selection":"print",
 "context-viewsource":"code","context-viewpartialsource-selection":"code",
 "context-inspect":"inspect","manage-saved-logins":"password","fill-login":"password",
 "context-use-mini-window":"new-window",
 # tab menu (Firefox)
 "context_openANewTab":"new-tab","context_reloadTab":"reload","context_reloadSelectedTabs":"reload",
 "context_playTab":"play","context_playSelectedTabs":"play",
 "context_toggleMuteTab":"mute","context_toggleMuteSelectedTabs":"mute",
 "context_pinTab":"pin","context_pinSelectedTabs":"pin",
 "context_unpinTab":"unpin","context_unpinSelectedTabs":"unpin",
 "context_unloadTab":"sleep","context_duplicateTab":"duplicate","context_duplicateTabs":"duplicate",
 "context_bookmarkTab":"bookmark","context_bookmarkSelectedTabs":"bookmark",
 "context_moveTabOptions":"move","context_openTabInWindow":"new-window",
 "context_reopenInContainer":"container","context_selectAllTabs":"select-all",
 "context_shareSelectedTabs":"share","context_sendTabToDevice":"send",
 "context_closeTab":"close","context_closeDuplicateTabs":"close","context_closeTabOptions":"close",
 "context_undoCloseTab":"undo","context_moveTabToNewGroup":"tab-groups","context_moveTabToGroup":"tab-groups",
 # tab menu (Zen)
 "context_zenMoveToFolder":"folder","context_zenSplitTabs":"split",
 "context_zen-add-essential":"essentials","context_zen-remove-essential":"essentials",
 "context_zen-edit-tab-title":"rename","context_zen-edit-tab-icon":"emoji",
 "context_zen-reset-pinned-tab":"reload","context_zen-replace-pinned-url-with-current":"link",
 "context_zen-edit-pinned-url":"link",
}


MENU.update({
 # sidebar right-click (toolbar-context-menu)
 "toolbar-context-openANewTab":"new-tab","toolbar-context-reloadSelectedTab":"reload",
 "toolbar-context-reloadSelectedTabs":"reload","toolbar-context-bookmarkSelectedTab":"bookmark",
 "toolbar-context-bookmarkSelectedTabs":"bookmark","toolbar-context-selectAllTabs":"select-all",
 "toolbar-context-undoCloseTab":"undo","zen-context-menu-compact-mode":"sidebar",
 "zen-context-menu-new-folder":"folder-plus","zen-context-menu-new-folder-toolbar":"folder-plus",
 'menuitem[data-l10n-id="zen-toolbar-context-new-folder"]':"folder-plus",
 'menuitem[command="cmd_zenOpenFolderCreation"]':"folder-plus",
 ':is(menu, menuitem)[data-l10n-id="zen-panel-ui-live-folder-create"]':"folder",
 'menuitem[command="cmd_zenOpenZenThemePicker"]':"palette",
 'menuitem[data-l10n-id="zen-workspaces-change-theme"]':"palette",
 ':is(menu, menuitem)[data-l10n-id="zen-workspaces-panel-context-default-profile"]':"user",
 "toolbar-context-customize-sidebar":"settings","toolbar-context-toggle-vertical-tabs":"sidebar",
 # tab menu submenus
 "context_moveToStart":"arrow-up","context_moveToEnd":"arrow-down",
 "context_openTabInMiniWindow":"new-window","context_closeTabsToTheStart":"arrow-up",
 "context_closeTabsToTheEnd":"arrow-down","context_closeOtherTabs":"close",
 "context_moveTabToGroupNewGroup":"plus","context_moveTabToSavedGroup":"tab-groups",
 "context_ungroupTab":"tab-groups","context_moveTabToSplitView":"split",
 "context_separateSplitView":"split","context_reverseSplitView":"split",
 "context_addNote":"rename","context_editNote":"rename",
 # page menu submenus
 "context-media-playbackrate":"speed","frame":"new-window",
 "context-showonlythisframe":"open","context-openframeintab":"new-tab",
 "context-openframe":"new-window","context-reloadframe":"reload",
 "context-bookmarkframe":"bookmark","context-saveframe":"save",
 "context-printframe":"print","context-viewframesource":"code","context-viewframeinfo":"info",
 # Zen space / folder / site menus
 "context_zenEditWorkspace":"rename","context_zenEditWorkspaceIcon":"emoji",
 "context_zenManageWorkspaces":"settings","context_zenUnloadWorkspace":"sleep",
 "context_zenUnloadAllOtherWorkspace":"sleep","context_zenDeleteWorkspace":"delete",
 "context_zenChangeWorkspaceTheme":"palette","context_zenShareWorkspace":"share",
 "context_zenFolderRename":"rename","context_zenFolderChangeIcon":"emoji",
 "context_zenFolderNewSubfolder":"folder-plus","context_zenFolderToSpace":"move",
 "context_zenChangeFolderSpace":"move","context_zenFolderUnloadAll":"sleep",
 "context_zenFolderUnpack":"open","context_zenFolderDelete":"delete",
 "context_zenShareFolder":"share","context_zenShareSplitView":"share",
 "context_zenLiveFolderOptions":"settings","context_zenOpenSiteSettings":"tune",
 "context_zenClearSiteData":"delete","context_zenOpenGetAddons":"extensions",
})

MENU.update({
 # containers + profiles submenus
 'menuitem[data-l10n-id="user-context-add-container2"]':"plus",
 'menuitem[data-l10n-id="user-context-manage-containers2"]':"settings",
 'menuitem[data-l10n-id="zen-workspace-default-profile"]':"user",
 # space routing
 'menuitem[data-l10n-id="tab-context-zen-add-domain-to-sr"]':"route",
 # site panel "..." menu: Manage Extensions has no id
 'menuitem[data-l10n-id="zen-site-data-manage-addons"]':"settings",
 # extension right-click (sidebar)
 "toolbar-context-manage-extension":"extensions","toolbar-context-remove-extension":"delete",
 "toolbar-context-report-extension":"flag",
 'menuitem[data-l10n-id="toolbar-context-menu-view-customize-toolbar-2"]':"brush",
 'menuitem[data-l10n-id="toolbar-context-menu-view-customize-toolbar"]':"brush",
})

MENU.update({
 # --- page menu: everything the sweep found ---
 "context-add-engine":"search","context-ask-chat":"magic","context-create-aitab":"magic",
 "context-openlinksmartwindow":"magic",
 "context-bidi-text-direction-toggle":"swap","context-bidi-page-direction-toggle":"swap",
 "context-copy-link-to-highlight":"link","context-copy-clean-link-to-highlight":"link",
 "context-remove-highlight":"delete","context-leave-dom-fullscreen":"fullscreen",
 "context-media-eme-learnmore":"help","context-media-showcontrols":"eye",
 "context-media-hidecontrols":"private","context-openlinkincontainertab":"container",
 "context-openlinkincurrent":"open","context-previewlink":"eye",
 "context-sendaudio":"email","context-sendimage":"email","context-sendvideo":"email",
 "context-setDesktopBackground":"media","context-viewimagedesc":"info",
 "context-viewsource-goToLine":"list","context-visual-search":"search",
 "context-inspect-a11y":"inspect","fill-login-generated-password":"password",
 "use-relay-mask":"shield",
 "spell-add-dictionaries-main":"download","spell-add-dictionaries":"download",
 "spell-add-to-dictionary":"plus","spell-dictionaries":"translate",
 "spell-no-suggestions":"help","spell-undo-add-to-dictionary":"undo",
 # PDF viewer
 "context-pdfjs-copy":"copy","context-pdfjs-cut":"cut","context-pdfjs-paste":"paste",
 "context-pdfjs-delete":"delete","context-pdfjs-undo":"undo","context-pdfjs-redo":"redo",
 "context-pdfjs-select-all":"select-all","context-pdfjs-save-page":"save",
 "context-pdfjs-copy-page":"copy","context-pdfjs-cut-page":"cut","context-pdfjs-delete-page":"delete",
 "context-pdfjs-comment-selection":"chat","context-pdfjs-highlight-selection":"brush",
 # Zen page items added by code
 "context-zenOpenLinkInGlance":"glance","context-zenSplitLink":"split",
 # tab menu
 "context_zen-edit-pinned-page":"rename","context_askChat":"magic","context_askChatSummarize":"magic",
 "context_createAITab":"magic","context_fullscreenExit":"fullscreen",
 "context_moveSplitViewToNewGroup":"tab-groups","context_ungroupSplitView":"tab-groups",
 ".share-tab-url-item":"share",".share-copy-link":"link",".share-qrcode-item":"qr",
 ".share-windows-item":"share",".share-mac-picker-item":"share",
 # Send to Device lists (devices are added by code)
 ":is(#context-sendlinktodevice, #context-sendpagetodevice, #context_sendTabToDevice) menupopup > menuitem":"mobile",
 # sidebar / toolbar menu
 "toolbar-context-customize":"brush","toolbar-context-full-screen-exit":"fullscreen",
 "toolbar-context-move-to-panel":"move","toolbar-context-remove-from-toolbar":"delete",
 "context_zenSpaceRoutingSettings":"route",
 # downloads, library, boosts, spaces (Zen menus built in code)
 'menuitem[data-l10n-id="downloads-cmd-copy-download-link"]':"link",
 'menuitem[data-l10n-id="downloads-cmd-pause"]':"pause",
 'menuitem[data-l10n-id="downloads-cmd-resume"]':"play",
 'menuitem[data-l10n-id="downloads-cmd-show-menuitem-2"]':"folder",
 'menuitem[data-l10n-id="downloads-cmd-unblock"]':"shield",
 'menuitem[data-l10n-id="library-boosts-menu-edit"]':"rename",
 'menuitem[data-l10n-id="library-downloads-menu-copy"]':"copy",
 'menuitem[data-l10n-id="library-downloads-menu-delete"]':"delete",
 'menuitem[data-l10n-id="library-downloads-menu-hide"]':"private",
 'menuitem[data-l10n-id="library-downloads-menu-open"]':"open",
 'menuitem[data-l10n-id="library-history-menu-forget"]':"delete",
 'menuitem[data-l10n-id="library-history-menu-open"]':"open",
 'menuitem[data-l10n-id="library-media-menu-copy"]':"copy",
 'menuitem[data-l10n-id="library-media-menu-open"]':"open",
 'menuitem[data-l10n-id="places-forget-domain-data"]':"delete",
 'menuitem[data-l10n-id="zen-boost-edit-delete"]':"delete",
 'menuitem[data-l10n-id="zen-boost-edit-rename"]':"rename",
 'menuitem[data-l10n-id="zen-boost-edit-reset"]':"reload",
 'menuitem[data-l10n-id="zen-boost-edit-shuffle"]':"dice",
 'menuitem[data-l10n-id="zen-boost-load"]':"open",
 'menuitem[data-l10n-id="zen-boost-save"]':"save",
 'menuitem[data-l10n-id="zen-panel-ui-workspaces-create"]':"plus",
 'menuitem[data-l10n-id="zen-workspaces-panel-change-icon"]':"emoji",
 'menuitem[data-l10n-id="zen-workspaces-panel-change-name"]':"rename",
 'menuitem[data-l10n-id="zen-menubar-appearance"]':"palette",
 ':is(menu, menuitem)[data-l10n-id="zen-panel-ui-spaces-label"]':"spaces",
})

# Toolbar-style buttons (3-dot menu, sidebar): id -> file
BUTTONS = {
 "appMenu-new-tab-button2":"new-tab","appMenu-new-window-button2":"new-window",
 "appMenu-new-zen-unsynced-window-button":"new-window","appMenu-new-classic-window-button":"new-window",
 "appMenu-new-ai-window-button":"new-window","appMenu-new-private-window-button2":"private",
 "appMenu-history-button":"history","appMenu-bookmarks-button":"bookmark",
 "appMenu-tab-groups-button":"tab-groups","appMenu-downloads-button":"download",
 "appMenu-passwords-button":"password","appMenu-extensions-themes-button":"extensions",
 "appMenu-unified-extensions-button":"extensions","appMenu-print-button2":"print",
 "appMenu-save-file-button2":"save","appMenu-translate-button":"translate",
 "appMenu-find-button2":"search","appMenu-zoomReduce-button2":"minus",
 "appMenu-zoomEnlarge-button2":"plus","appMenu-fullscreen-button2":"fullscreen",
 "appMenu-settings-button":"settings","appMenu-more-button2":"more",
 "appMenu-help-button2":"help","appMenu-quit-button2":"quit",
 # sidebar / toolbar
 "PanelUI-menu-button":"more","zen-toggle-compact-mode":"sidebar","zen-expand-sidebar-button":"sidebar",
 "reload-button":"reload","back-button":"back","forward-button":"forward",
 "zen-create-new-button":"plus","tabs-newtab-button":"plus","vertical-tabs-newtab-button":"plus",
 "zen-site-data-icon-button":"tune","downloads-button":"download",
 "unified-extensions-button":"extensions",
}


BUTTONS.update({
 # History
 "appMenuRecentlyClosedTabs":"undo","appMenuRecentlyClosedWindows":"new-window",
 "appMenuSearchHistory":"search","appMenu-restoreSession":"history",
 "appMenuClearRecentHistory":"delete","PanelUI-historyMore":"history",
 # Bookmarks
 "panelMenuBookmarkThisPage":"bookmark","panelMenu_searchBookmarks":"search",
 "panelMenu_viewBookmarksToolbar":"list","panelMenu_showAllBookmarks":"list",
 # Library
 "appMenu-library-bookmarks-button":"bookmark","appMenu-library-history-button":"history",
 "appMenu-library-downloads-button":"download",
 # More tools
 "appmenu-moreTools-button":"brush","appmenu-abouttranslations-button":"translate",
 "appmenu-edit-pdf-button":"rename",
 '[id$="menu_devToolbox"]':"inspect",'[id$="menu_devtools_remotedebugging"]':"inspect",
 '[id$="menu_browserToolbox"]':"wrench",'[id$="menu_browserContentToolbox"]':"wrench",
 '[id$="menu_browserConsole"]':"code",'[id$="menu_responsiveUI"]':"mobile",
 '[id$="menu_eyedropper"]':"eyedropper",'[id$="menu_taskManager"]':"speed",
 '[id$="menu_pageSource"]':"code",'[id$="extensionsForDevelopers"]':"extensions",
 # Help
 "appMenu_menu_openHelp":"help","appMenu_feedbackPage":"chat",
 "appMenu_helpSafeMode":"wrench","appMenu_troubleShooting":"wrench",
 "appMenu_help_reportBrokenSite":"flag","appMenu_menu_HelpPopup_reportPhishingtoolmenu":"shield",
 "appMenu_helpPolicySupport":"shield","appMenu_aboutName":"info",
 "appMenu_helpSwitchDevice":"mobile",
 # Account
 "PanelUI-fxa-menu-get-firefox-mobile":"mobile","PanelUI-fxa-menu-account-signout-button":"quit",
 "PanelUI-fxa-menu-monitor-button":"shield","PanelUI-fxa-menu-relay-button":"shield",
 "PanelUI-fxa-menu-vpn-button":"shield",
})

BUTTONS.update({
 # Secure sync page
 'toolbarbutton[data-l10n-id="fxa-menu-manage-sync-settings"]':"settings",
 'toolbarbutton[data-l10n-id="fxa-menu-add-device"]':"plus",
 'toolbarbutton[data-l10n-id="fxa-menu-manage-devices"]':"devices",
 'toolbarbutton[data-l10n-id="fxa-menu-device-missing"]':"help",
 # More Tools > Browser tools (copied items keep only key / label)
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_toggleToolbox"]':"inspect",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_aboutProcesses"]':"speed",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_viewSource"]':"code",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_browserToolbox"]':"wrench",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_browserConsole"]':"terminal",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[key="key_responsiveDesignMode"]':"mobile",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[label="Remote Debugging"]':"devices",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[label="Eyedropper"]':"eyedropper",
 ':is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) toolbarbutton[label="Extensions for Developers"]':"extensions",
 # site panel (sliders button in the search bar)
 "zen-site-data-header-share":"share","zen-site-data-header-screenshot":"screenshot",
 "zen-site-data-header-boost":"magic","zen-site-data-header-bookmark":"bookmark",
 "zen-site-data-new-addon-button":"plus","zen-site-data-actions":"more",
 "zen-site-data-reader-mode":"reader",
 "zen-site-data-security-info":"shield",
 '#zen-site-data-security-info[identity="not-secure"]':"warning",
 '#zen-site-data-security-info[identity="extension"]':"extensions",
 # tab close button
 ".tabbrowser-tab .tab-close-button":"close",
 # search bar buttons
 "translations-button-icon":"translate","zen-copy-current-url-button":"link",  # see also #zen-copy-url-button (appended)
})

used = set(MENU.values()) | set(BUTTONS.values()) | {"zoom","chevron-right","chevron-down","history","download","magic","spaces","media","route","search","tune","heart","brush","back","reload","rename"}
missing = used - set(FILES)
assert not missing, missing

def sel_of(k): return k if k[0] in '[:.#' or ' ' in k or '[' in k else '#'+k
def u(f): return f'url("icons/{f}.png")'

L = []
L.append("""/* ==========================================================================
   Icons for the Material theme (Icons8 "Plumpy" style)
   Every icon is a PNG in the icons/ folder next to this file (the active
   icon pack, tinted to the theme colour at install time; see
   src/icons/README.md). A missing file just shows as an empty space.
   --zm-icon-size comes from palette.css.
   This file is generated by tools/gen_icons_css.py; edit the mapping there.
   ========================================================================== */

""")

MENUS = "#contentAreaContextMenu, #tabContextMenu, #toolbar-context-menu, #zenFolderActions, #zenWorkspaceMoreActions, #zenSiteDataActions, #downloadsContextMenu, #zenBoostContextMenu"
L.append(f"""/* ---- Right-click menus: switch on the icon slot ------------------------- */
/* Every plain item in these menus (and their submenus) gets an icon-sized
   slot, so text lines up whether or not the item has an icon. Items that
   bring their own icon (extensions, containers) and checkboxes are left
   alone. Specificity is kept at zero (:where) so the per-item rules win. */
:where({MENUS}) :where(menuitem, menu):not(.menuitem-iconic, .menu-iconic, [image], [type="checkbox"], [type="radio"], [checked]) > .menu-icon {{
  display: revert !important;
  visibility: hidden !important;
  appearance: none !important;
  width: var(--zm-icon-size) !important;
  height: var(--zm-icon-size) !important;
  margin-inline-end: 10px !important;
  object-fit: contain !important;
}}
""")
msel = ",\n".join(f"{sel_of(k)} > .menu-icon" for k in MENU)
L.append(f"""/* Items that have an icon below */
{msel} {{
  display: revert !important;
  visibility: inherit !important;
  appearance: none !important;
  width: var(--zm-icon-size) !important;
  height: var(--zm-icon-size) !important;
  margin-inline-end: 10px !important;
  object-fit: contain !important;
}}

/* Back / forward / reload / star row: Firefox pads these icons by 7px, so
   the box has to be icon + padding or the icon shrinks to a dot */
#context-navigation > menuitem > .menu-icon {{
  width: calc(var(--zm-icon-size) + 14px) !important;
  height: calc(var(--zm-icon-size) + 14px) !important;
  padding: 7px !important;
  margin: 0 !important;
  box-sizing: border-box !important;
}}
""")
L.append("/* ---- Right-click menu items ------------------------------------------- */")
for k, f in MENU.items():
    sk = sel_of(k)
    L.append(f"{sk} {{ --menuitem-icon: {u(f)} !important; }}\n{sk} > .menu-icon {{ content: {u(f)} !important; }}")
L.append("")
L.append("/* ---- 3-dot menu (and its submenus), sidebar and toolbar buttons -------- */")
for k, f in BUTTONS.items():
    L.append(f"{sel_of(k)} {{ list-style-image: {u(f)} !important; }}")
L.append(f"""
/* Show the icon slot on 3-dot menu items that normally have none
   (Tab groups, Sign Out, Help items, More Tools items...) */
:is(#appMenu-popup, #customizationui-widget-panel) .subviewbutton:is([id], [data-l10n-id]):not(#appMenu-fxa-label2, #PanelUI-fxa-menu-manage-account-button, .subviewbutton-back) > .toolbarbutton-icon {{
  display: flex !important;
  width: var(--zm-icon-size) !important;
  height: var(--zm-icon-size) !important;
}}

/* Submenu header back arrow */
.subviewbutton-back {{
  list-style-image: {u("back")} !important;
}}

/* Submenu arrows: Plumpy chevrons */
menupopup > menu::after {{
  background-image: {u("chevron-right")} !important;
  background-repeat: no-repeat !important;
  background-position: center !important;
  background-size: contain !important;
  fill-opacity: 1 !important;
  opacity: 0.8;
}}

.subviewbutton-nav::after {{
  content: {u("chevron-right")} !important;
  width: var(--zm-icon-size);
  height: var(--zm-icon-size);
  opacity: 0.8;
}}

.subviewbutton-nav-down::after {{
  content: {u("chevron-down")} !important;
}}

/* "Zoom" row: add an icon in front of the label */
#appMenu-zoom-controls::before {{
  content: "";
  width: var(--zm-icon-size);
  height: var(--zm-icon-size);
  margin-inline: 0 14px;
  background: {u("zoom")} center / contain no-repeat;
  flex-shrink: 0;
}}

#appMenu-zoom-controls > .toolbarbutton-text {{
  padding-inline-start: 0 !important;
}}
""")

L.append(f"""
/* ---- Secure sync -------------------------------------------------------- */
/* "Sync is On" status icon */
.fxa-menu-sync-status-icon {{
  list-style-image: {u("reload")} !important;
  content: {u("reload")} !important;
}}

/* "Sync <device> Now": Zen pads it as if it had no icon; give it one */
#PanelUI-fxa-menu-syncnow-button::before {{
  content: "";
  width: var(--zm-icon-size);
  height: var(--zm-icon-size);
  margin-inline-end: 14px;
  background: {u("reload")} center / contain no-repeat;
  flex-shrink: 0;
}}

#PanelUI-fxa-menu-syncnow-button > hbox {{
  padding-inline-start: 0 !important;
}}

/* Browser tools items have no id; show their icon slot too */
:is(#appmenu-developer-tools-view, #PanelUI-developer-tools-view) .subviewbutton > .toolbarbutton-icon {{
  display: flex !important;
  width: var(--zm-icon-size) !important;
  height: var(--zm-icon-size) !important;
}}

/* ---- Search-bar sliders button ----------------------------------------- */
#zen-site-data-icon-button image,
#zen-site-data-icon-button:where([starred], [boosting]) image {{
  list-style-image: {u("tune")} !important;
}}

/* Zen never sizes these two icons (its own SVGs are 16px by nature), so the
   72px PNGs showed at full size. Pin them to icon size. */
#zen-site-data-icon-button image,
#zen-site-data-actions > .toolbarbutton-icon,
#translations-button-icon,
#zen-copy-current-url-button image {{
  width: 16px !important;
  height: 16px !important;
  min-width: 16px !important;
  min-height: 16px !important;
  object-fit: contain !important;
}}

/* ---- Library sidebar (Downloads / History / Spaces ...) ----------------- */
/* Zen animates these from a 36-frame sprite strip; swap in one still icon */
.zen-library-tab-icon-image,
.empty-state-icon-image {{
  width: var(--zen-library-sprite-size) !important;
  background-size: contain !important;
  background-repeat: no-repeat !important;
  background-position: center !important;
  animation: none !important;
  transform: none !important;
  opacity: 0.75;
}}

.zen-library-tab[active] .zen-library-tab-icon-image {{
  opacity: 1;
}}
""")
for sec, f in [("history","history"),("downloads","download"),("boosts","magic"),
               ("spaces","spaces"),("media","media"),("space-routing","route")]:
    L.append(f'[data-section="{sec}"] :is(.zen-library-tab-icon-image, .empty-state-icon-image) {{ background-image: {u(f)} !important; }}')
L.append(f"""
/* Search box and Filter button icons */
.zen-library-search-box img {{ content: {u("search")} !important; opacity: 0.8; }}
.zen-library-filter-button img {{ content: {u("tune")} !important; opacity: 0.8; }}

/* Footer: close, customize, donate */
#zen-library-footer toolbarbutton[data-l10n-id="library-footer-close-button"] > .toolbarbutton-icon {{ content: {u("back")} !important; }}
#zen-library-footer toolbarbutton[data-l10n-id="library-footer-customize-button"] > .toolbarbutton-icon {{ content: {u("brush")} !important; }}
#zen-library-footer toolbarbutton[data-l10n-id="library-footer-donate-button"] > .toolbarbutton-icon {{ content: {u("heart")} !important; }}
""")
L.append("""
/* ---- Copy-link button in the search bar ---------------------------------
   Its id is #zen-copy-url-button and Zen sets the icon on the inner image */
#zen-copy-url-button image {
  list-style-image: url("icons/link.png") !important;
  width: 16px !important;
  height: 16px !important;
  min-width: 16px !important;
  min-height: 16px !important;
  object-fit: contain !important;
}
""")
open(out, "w").write("\n".join(L))

print(len(used), "icon files,", len(MENU), "menu entries,", len(BUTTONS), "buttons")
