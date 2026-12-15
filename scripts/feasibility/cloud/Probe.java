package local.tdc.storage;

import android.app.Activity;
import android.content.*;
import android.database.Cursor;
import android.media.MediaExtractor;
import android.net.Uri;
import android.os.*;
import android.os.storage.*;
import android.provider.DocumentsContract;
import android.provider.MediaStore;
import android.util.Log;
import java.io.*;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.util.*;
import static local.tdc.storage.Transaction.require;

/** Isolated synthetic AVD only. Only the separate video probe requests media access. */
public final class Probe extends Activity {
    static final String OWNER = "local.tdc.storage.owner", READER = "local.tdc.storage.reader";
    static final String VIDEO = "local.tdc.storage.video";
    static final String FULL = android.Manifest.permission.READ_MEDIA_VIDEO;
    static final String SELECTED = android.Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED;
    static final String PLAYER = "local.household.tvprobe";
    static final int READ = Intent.FLAG_GRANT_READ_URI_PERMISSION;
    static final int WRITE = Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
    static final int PERSIST = Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION;
    static final String DOCS = "com.android.externalstorage.documents";
    private static FileOutputStream held;
    private static byte initial;
    private SharedPreferences prefs;
    private ContentResolver resolver;
    private String nonce, command;
    private StorageVolume disk;
    private File root;

    private byte[] bytes(InputStream input) throws IOException {
        try (InputStream stream = input) {
            byte[] data = stream.readNBytes(2_000_001);
            require(data.length < 2_000_001);
            return data;
        }
    }

    private byte[] asset(String name) throws IOException { return bytes(getAssets().open(name + ".mp4")); }
    private byte[] ownedMeta() throws Exception { return Transaction.metadata("owned", asset("night")); }

    private void verify(Uri uri, byte[] expected) throws IOException {
        require("content".equals(uri.getScheme()));
        require(Arrays.equals(bytes(resolver.openInputStream(uri)), expected));
    }

    private void result(String code) {
        Log.i("TDCStorage", nonce + " " + code);
        // A temporary picker grant is scoped to the receiving activity stack.
        if (!code.equals("holding") && !code.equals("temporary")) finish();
    }

    // Only fixed field names, enum-like values and counts. No exception messages.
    private void note(String field, String value) {
        Log.i("TDCStorage", nonce + " diag " + field + " " + value);
    }

    private void phase(String step) { note("phase", step); }

    private void identify(Uri uri) throws Exception {
        Log.i("TDCStorage", nonce + " uri " + digest(uri.toString().getBytes("UTF-8")));
    }

    private String digest(byte[] data) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(data);
        StringBuilder hex = new StringBuilder();
        for (byte b : digest) hex.append(String.format(Locale.ROOT, "%02x", b & 255));
        return hex.toString();
    }

    private void detached() throws Exception {
        for (StorageVolume v : getSystemService(StorageManager.class).getStorageVolumes())
            require(!v.isRemovable() || !Environment.MEDIA_MOUNTED.equals(v.getState()));
        Log.i("TDCStorage", nonce + " pid " + android.os.Process.myPid());
        if (held == null || !held.getFD().valid()) { result("no_descriptor"); return; }
        // Rewrite the identical first byte without appending to a surviving stage.
        // Success is inconclusive. Only an actual I/O exception is evidence here.
        try {
            if (held.getChannel().write(ByteBuffer.wrap(new byte[]{initial}), 0) != 1) {
                result("short_write"); return;
            }
        } catch (IOException e) { result("write_failed"); return; }
        try { held.getFD().sync(); }
        catch (IOException e) { result("sync_failed"); return; }
        result("write_synced");
    }

    private void init() throws Exception {
        for (File f : getExternalFilesDirs(null)) {
            if (f == null || !Environment.isExternalStorageRemovable(f)
                    || !Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState(f))) continue;
            require(disk == null);
            disk = getSystemService(StorageManager.class).getStorageVolume(f);
            root = new File(f, "transaction");
        }
        require(disk != null && !disk.isPrimary() && disk.isRemovable() && !disk.isEmulated()
                && disk.getUuid() != null && disk.getMediaStoreVolumeName() != null);
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        nonce = getIntent().getStringExtra("token");
        command = getIntent().getAction();
        if (nonce == null || !nonce.matches("[a-f0-9]{16}") || command == null) { finish(); return; }
        prefs = getSharedPreferences("probe", MODE_PRIVATE);
        resolver = getContentResolver();
        try {
            if (VIDEO.equals(getPackageName())) {
                require(OWNER.equals(getCallingPackage()) && getPackageManager().checkSignatures(OWNER, VIDEO)
                        == android.content.pm.PackageManager.SIGNATURE_MATCH);
                init();
                if (command.equals("video_request")) {
                    require(accessMode().equals("none"));
                    requestPermissions(new String[]{FULL, SELECTED}, 9);
                } else {
                    require(command.equals("video_check"));
                    inspectVideo();
                }
                return;
            }
            if (command.equals("detached")) {
                detached();
                return;
            }
            if (command.startsWith("check_")) {
                permission();
                return;
            }
            if (command.startsWith("hold_") || command.equals("init")) {
                note("started_pid", Integer.toString(android.os.Process.myPid()));
                phase("volume");
            }
            init();
            runProbe();
        } catch (Exception e) {
            note("exception", e.getClass().getSimpleName());
            result("error_" + e.getClass().getSimpleName());
        }
    }

    private Uri stored(String key) { return Uri.parse(prefs.getString(key, "")); }

    private void save(String key, Uri uri) throws Exception {
        require(prefs.edit().putString(key, uri.toString()).commit());
    }

    private void runProbe() throws Exception {
        if (command.equals("init") || command.startsWith("hold_") || command.startsWith("recover_")) {
            phase("assets");
            byte[] incoming = asset("bay");
            Transaction tx = new Transaction(root, asset("night"), incoming, this::phase);
            if (command.equals("init")) {
                tx.initialize();
                result("initialized");
            } else if (command.startsWith("hold_")) {
                String stage = command.substring(5);
                initial = stage.equals("media") ? incoming[0] : (byte)'{';
                held = tx.interrupt(stage);
                phase("descriptor");
                require(held.getFD().valid());
                note("synced_bytes", Long.toString(held.getChannel().size()));
                require(held.getChannel().size() == (stage.equals("media") ? 65536 : 9));
                Log.i("TDCStorage", nonce + " pid " + android.os.Process.myPid());
                // Keep a drawable activity for am start -W while the descriptor stays open.
                android.widget.TextView status = new android.widget.TextView(this);
                status.setText("Synthetic write held");
                setContentView(status);
                phase("holding");
                result("holding");
            } else {
                tx.recover(command.substring(8));
                result("active_only");
            }
            return;
        }
        switch (command) {
            case "scan": scan(); break;
            case "snapshot": {
                byte[] record = Snapshot.encode(UUID.randomUUID(), asset("night"));
                put(MediaStore.Downloads.getContentUri(disk.getMediaStoreVolumeName()),
                    "snapshot", "Snapshot.json", "application/json", record);
                note("record_digest", digest(record));
                result("recorded");
                break;
            }
            case "marker":
                put(MediaStore.Downloads.getContentUri(disk.getMediaStoreVolumeName()),
                    "marker", "Guest.json", "application/json", ownedMeta());
                result("marked");
                break;
            case "create": {
                Uri collection = MediaStore.Downloads.getContentUri(disk.getMediaStoreVolumeName());
                try {
                    put(collection, "movie", "Owned.mp4", "video/mp4", asset("night"));
                    put(collection, "sidecar", "Owned.json", "application/json", ownedMeta());
                    result("created");
                } catch (SecurityException | IllegalArgumentException e) { result("unsupported"); }
                break;
            }
            case "video_request": case "video_check": {
                require(OWNER.equals(getPackageName()));
                // Text only. No data, ClipData, URI grants or owner video reference.
                startActivityForResult(new Intent(command).setClassName(VIDEO, Probe.class.getName())
                    .putExtra("token", nonce).putExtra("sidecar", stored("sidecar").toString()), 8);
                break;
            }
            case "control": case "offer": case "return_refs": {
                boolean back = command.equals("return_refs");
                Intent i = new Intent(back ? "restore" : command.equals("offer") ? "accept" : "no_grant")
                    .setClassName(back ? OWNER : READER, Probe.class.getName())
                    .putExtra("token", nonce).putExtra("movie", stored("movie").toString())
                    .putExtra("sidecar", stored("sidecar").toString());
                if (command.equals("offer")) i.setData(stored("movie")).addFlags(READ | PERSIST);
                try { startActivity(i); finish(); }
                catch (SecurityException e) { result("unsupported"); }
                break;
            }
            case "no_grant": case "accept": case "restore": {
                Log.i("TDCStorage", nonce + " flags " + (getIntent().getFlags() & (READ | WRITE | PERSIST)));
                Uri movie = Uri.parse(getIntent().getStringExtra("movie"));
                Uri sidecar = Uri.parse(getIntent().getStringExtra("sidecar"));
                require("media".equals(movie.getAuthority()) && "media".equals(sidecar.getAuthority()));
                save("movie", movie);
                save("sidecar", sidecar);
                identify(movie);
                if (command.equals("accept")) {
                    require(movie.equals(getIntent().getData())
                        && (getIntent().getFlags() & (READ | WRITE | PERSIST)) == (READ | PERSIST));
                    if (!accessible(movie, asset("night"))) { result("denied"); break; }
                    require(!accessible(sidecar, ownedMeta()));
                    boolean taken = take(movie, READ);
                    if (taken) {
                        for (UriPermission p : resolver.getPersistedUriPermissions())
                            if (movie.equals(p.getUri()) && p.isReadPermission())
                                require(prefs.edit().putLong("taken", p.getPersistedTime()).commit());
                    }
                    result(taken ? "persisted" : "temporary");
                } else {
                    boolean video = accessible(movie, asset("night"));
                    boolean json = accessible(sidecar, ownedMeta());
                    result(video ? (json ? "both" : "video_only") : (json ? "json_only" : "denied"));
                }
                break;
            }
            case "fresh":
                require(prefs.getAll().isEmpty() && resolver.getPersistedUriPermissions().isEmpty()
                    && !root.exists());
                result("fresh");
                break;
            case "release_tree": {
                Uri tree = stored("tree");
                resolver.releasePersistableUriPermission(tree, READ | WRITE);
                for (UriPermission p : resolver.getPersistedUriPermissions())
                    require(!tree.equals(p.getUri()));
                result("released");
                break;
            }
            case "tree_denied":
                result(accessible(stored("treeMovie"), asset("bay")) ? "still_readable" : "denied");
                break;
            case "revoke":
                revokeUriPermission(stored("movie"), READ);
                result("revoked");
                break;
            case "revoked":
                require(!persisted(stored("movie"), READ));
                result(accessible(stored("movie"), asset("night")) ? "still_readable" : "denied");
                break;
            case "survival":
                identify(stored("external"));
                result(accessible(stored("external"), asset("bay")) ? "intact" : "unavailable");
                break;
            case "play": case "play_denied": {
                Uri source = stored("external");
                identify(source);
                Intent view = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LEANBACK_LAUNCHER)
                    .setClassName(PLAYER, PLAYER + ".MainActivity");
                try {
                    if (command.equals("play")) {
                        if (!accessible(source, asset("bay"))) { result("denied"); break; }
                        grantUriPermission(PLAYER, source, READ);
                    } else revokeUriPermission(PLAYER, source, READ);
                    // This disposable guest contains no user data. Plain text conveys
                    // only the identifier. Never put a grant-bearing URI item here.
                    ClipData clip = ClipData.newPlainText("fixture", "tdc-fixture:" + nonce + ":" + source);
                    PersistableBundle extras = new PersistableBundle();
                    extras.putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true);
                    clip.getDescription().setExtras(extras);
                    getSystemService(ClipboardManager.class).setPrimaryClip(clip);
                    startActivity(view);
                    result("started");
                } catch (ActivityNotFoundException | SecurityException e) { result("unsupported"); }
                break;
            }
            default: picker();
        }
    }

    private boolean accessible(Uri uri, byte[] expected) throws Exception {
        String field = expected.length > 0 && expected[0] == '{' ? "metadata_open" : "video_open";
        try { verify(uri, expected); note(field, "exact"); return true; }
        catch (SecurityException e) { note(field, "security"); return false; }
        catch (FileNotFoundException e) { note(field, "not_found"); return false; }
    }

    private String rowState(Uri uri) {
        try (Cursor rows = resolver.query(uri, new String[]{"_display_name"}, null, null, null)) {
            if (rows == null) return "null_cursor";
            return rows.moveToFirst() ? "visible" : "empty";
        } catch (SecurityException e) { return "security"; }
        catch (RuntimeException e) { return "query_error"; }
    }

    // A separate owner query distinguishes a filtered recipient view from
    // an empty collection or a different MediaStore row after remount.
    private void inventory(Uri original) throws Exception {
        Uri collection = MediaStore.Downloads.getContentUri(disk.getMediaStoreVolumeName());
        try (Cursor rows = resolver.query(collection, new String[]{"_id"},
                "_display_name=? AND relative_path=?", new String[]{"Owned.mp4", "Download/Probe/"}, null)) {
            if (rows == null) { note("inventory", "null_cursor"); return; }
            if (!rows.moveToFirst()) { note("inventory", "empty"); return; }
            if (rows.getCount() != 1) { note("inventory", "ambiguous"); return; }
            Uri current = ContentUris.withAppendedId(collection, rows.getLong(0));
            note("inventory", current.equals(original) ? "same_row" : "different_row");
            note("inventory_read", readState(current, asset("night")));
        } catch (SecurityException e) { note("inventory", "security"); }
        catch (RuntimeException e) { note("inventory", "query_error"); }
    }

    private String readState(Uri uri, byte[] expected) {
        if (!"content".equals(uri.getScheme())) return "invalid";
        try {
            InputStream in = resolver.openInputStream(uri);
            if (in == null) return "null_stream";
            return Arrays.equals(bytes(in), expected) ? "exact" : "mismatch";
        } catch (SecurityException e) { return "security"; }
        catch (FileNotFoundException e) { return "not_found"; }
        catch (IOException e) { return "io_error"; }
        catch (RuntimeException e) { return "provider_error"; }
    }

    private void permission() throws Exception {
        boolean tree = command.equals("check_tree"), owner = command.equals("check_owner");
        boolean item = owner || command.equals("check_item");
        require(item || tree || command.equals("check_external"));
        Uri saved = stored(tree ? "tree" : item ? "movie" : "external");
        boolean valid = "content".equals(saved.getScheme()) && saved.getAuthority() != null;
        note("reference", valid ? "content" : "missing_or_invalid");
        if (valid) identify(saved);
        phase("grants");
        boolean match = false, read = false, write = false;
        try {
            List<UriPermission> grants = resolver.getPersistedUriPermissions();
            note("grant_count", Integer.toString(grants.size()));
            for (UriPermission grant : grants) {
                if (!grant.getUri().equals(saved)) continue;
                match = true;
                if (command.equals("check_item")) {
                    long taken = prefs.getLong("taken", -1);
                    note("grant_time", taken < 0 ? "unknown" :
                        grant.getPersistedTime() == taken ? "same" : "changed");
                }
                read = grant.isReadPermission();
                write = grant.isWritePermission();
            }
            note("grant_match", Boolean.toString(match));
            note("grant_read", Boolean.toString(read));
            note("grant_write", Boolean.toString(write));
        } catch (RuntimeException e) {
            note("grant_match", "query_error");
            note("exception", e.getClass().getSimpleName());
            read = write = false;
        }
        phase("volume");
        try { init(); }
        catch (Exception e) {
            note("volume", "unavailable");
            note("exception", e.getClass().getSimpleName());
            result("unavailable");
            return;
        }
        note("volume", "mounted");
        String name = disk.getMediaStoreVolumeName();
        try { note("registered", Boolean.toString(MediaStore.getExternalVolumeNames(this).contains(name))); }
        catch (RuntimeException e) { note("registered", "query_error"); }
        if (owner) inventory(saved);
        if (!valid) { result("unavailable"); return; }
        if (item) {
            try { note("volume_match", Boolean.toString(name.equals(MediaStore.getVolumeName(saved)))); }
            catch (IllegalArgumentException e) { note("volume_match", "invalid"); }
        }
        Uri target = tree ? stored("treeMovie") : saved;
        phase("query");
        note("row", "content".equals(target.getScheme()) ? rowState(target) : "invalid");
        phase("open");
        String opened = readState(target, asset(item ? "night" : "bay"));
        note("read", opened);
        // Never short-circuit the diagnostic open on an absent grant or failed query.
        if (!opened.equals("exact") || (!owner && (!read || (tree && !write)))) {
            result("unavailable");
            return;
        }
        if (tree) {
            phase("scratch");
            scratch(saved);
            note("scratch", "exact");
        }
        result(tree ? "writable" : owner ? "owner_exact" : "persisted");
    }

    private String accessMode() {
        if (checkSelfPermission(FULL) == android.content.pm.PackageManager.PERMISSION_GRANTED) return "full";
        if (checkSelfPermission(SELECTED) == android.content.pm.PackageManager.PERMISSION_GRANTED) return "partial";
        return "none";
    }

    @Override public void onRequestPermissionsResult(int request, String[] names, int[] decisions) {
        super.onRequestPermissionsResult(request, names, decisions);
        try {
            require(request == 9 && VIDEO.equals(getPackageName()) && command.equals("video_request"));
            if (decisions.length == 0) { result("cancelled"); return; }
            require(Arrays.equals(names, new String[]{FULL, SELECTED}) && decisions.length == 2);
            note("callback", decisions[0] == android.content.pm.PackageManager.PERMISSION_GRANTED
                ? "granted" : "denied");
            inspectVideo();
        } catch (Exception e) { result("error_" + e.getClass().getSimpleName()); }
    }

    private void inspectVideo() throws Exception {
        require(getIntent().getData() == null && getIntent().getClipData() == null
                && (getIntent().getFlags() & (READ | WRITE | PERSIST)) == 0
                && resolver.getPersistedUriPermissions().isEmpty());
        String mode = accessMode();
        note("access", mode);
        String volume = disk.getMediaStoreVolumeName();
        require(MediaStore.getExternalVolumeNames(this).contains(volume));
        Uri sidecar = Uri.parse(getIntent().getStringExtra("sidecar"));
        require(sidecar.equals(ContentUris.withAppendedId(MediaStore.Downloads.getContentUri(volume),
                ContentUris.parseId(sidecar))));
        note("json_read", readState(sidecar, ownedMeta()));
        Uri collection = MediaStore.Video.Media.getContentUri(volume);
        try (Cursor rows = resolver.query(collection, new String[]{"_id"},
                "_display_name=? AND relative_path=?", new String[]{"Seed.mp4", "Movies/Incoming/"}, null)) {
            if (rows == null) { result("null_cursor"); return; }
            if (!rows.moveToFirst()) { result("not_visible"); return; }
            require(rows.getCount() == 1);
            Uri target = ContentUris.withAppendedId(collection, rows.getLong(0));
            identify(target);
            inspect(target); // Exact bytes, seekable file descriptor, expected audio and video tracks.
            result("video_exact");
        } catch (SecurityException e) { result("denied"); }
        catch (FileNotFoundException e) { result("unavailable"); }
    }

    private void scan() throws Exception {
        Uri collection = MediaStore.Video.Media.getContentUri(disk.getMediaStoreVolumeName());
        try (Cursor c = resolver.query(collection, new String[]{"_id"},
                "_display_name=? AND relative_path=?", new String[]{"Seed.mp4", "Movies/Incoming/"}, null)) {
            if (c == null || !c.moveToFirst()) { result("not_visible"); return; }
            require(c.getCount() == 1);
            Uri row = ContentUris.withAppendedId(collection, c.getLong(0));
            result(accessible(row, asset("bay")) ? "readable" : "visible_denied");
        } catch (SecurityException e) { result("denied"); }
    }

    private void put(Uri collection, String key, String name, String mime, byte[] data) throws Exception {
        ContentValues v = new ContentValues();
        v.put("_display_name", name);
        v.put("relative_path", "Download/Probe/");
        v.put("mime_type", mime);
        v.put("is_pending", 1);
        Uri row = resolver.insert(collection, v);
        require(row != null);
        try (OutputStream out = resolver.openOutputStream(row)) { out.write(data); }
        v.clear();
        v.put("is_pending", 0);
        require(resolver.update(row, v, null, null) == 1);
        try (Cursor c = resolver.query(row, new String[]{"_display_name","relative_path"}, null, null, null)) {
            require(c.moveToFirst() && name.equals(c.getString(0)) && "Download/Probe/".equals(c.getString(1)));
        }
        verify(row, data);
        save(key, row);
    }

    private boolean persisted(Uri uri, int flags) {
        for (UriPermission p : resolver.getPersistedUriPermissions())
            if (uri.equals(p.getUri()) && p.isReadPermission() && ((flags & WRITE) == 0 || p.isWritePermission()))
                return true;
        return false;
    }

    private boolean take(Uri uri, int flags) {
        if ((flags & READ) == 0) return false;
        try { resolver.takePersistableUriPermission(uri, flags); }
        catch (SecurityException | IllegalArgumentException e) { return false; }
        return persisted(uri, flags);
    }

    private void picker() throws Exception {
        Intent i;
        switch (command) {
            case "tree": case "restore_tree":
                i = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).addFlags(READ | WRITE | PERSIST);
                break;
            case "open":
                i = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("video/mp4")
                    .addCategory(Intent.CATEGORY_OPENABLE).addFlags(READ | PERSIST);
                break;
            case "get":
                i = new Intent(Intent.ACTION_GET_CONTENT).setType("video/mp4").addCategory(Intent.CATEGORY_OPENABLE);
                break;
            case "pick": i = new Intent(MediaStore.ACTION_PICK_IMAGES).setType("video/*"); break;
            default: throw new IllegalArgumentException();
        }
        String folder = command.equals("restore_tree") ? "Download/Probe" : "Movies/Incoming";
        if (!command.equals("get") && !command.equals("pick"))
            i.putExtra(DocumentsContract.EXTRA_INITIAL_URI,
                DocumentsContract.buildDocumentUri(DOCS, disk.getUuid() + ":" + folder));
        try { startActivityForResult(i, 7); }
        catch (ActivityNotFoundException | SecurityException e) { result("unsupported"); }
    }

    private Uri child(Uri tree, String name) throws Exception {
        String id = DocumentsContract.getTreeDocumentId(tree);
        Uri children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, id);
        try (Cursor c = resolver.query(children, new String[]{"document_id", "_display_name"}, null, null, null)) {
            while (c.moveToNext()) if (name.equals(c.getString(1)))
                return DocumentsContract.buildDocumentUriUsingTree(tree, c.getString(0));
        }
        throw new FileNotFoundException();
    }

    private void scratch(Uri tree) throws Exception {
        Uri folder = DocumentsContract.buildDocumentUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree));
        Uri target = DocumentsContract.createDocument(resolver, folder, "application/json", nonce + ".json");
        if (target == null) throw new FileNotFoundException();
        try (OutputStream stream = resolver.openOutputStream(target)) { stream.write(ownedMeta()); }
        verify(target, ownedMeta());
    }

    private void selected(Uri u, int flags) throws Exception {
        require("content".equals(u.getScheme()) && (flags & READ) != 0);
        if (command.endsWith("tree")) {
            boolean restore = command.equals("restore_tree");
            String id = disk.getUuid() + (restore ? ":Download/Probe" : ":Movies/Incoming");
            if (!DOCS.equals(u.getAuthority()) || !id.equalsIgnoreCase(DocumentsContract.getTreeDocumentId(u))) {
                result("wrong_folder"); return;
            }
            if (restore) {
                Uri video = child(u, "Owned.mp4"), meta = child(u, "Owned.json");
                verify(video, asset("night"));
                verify(meta, ownedMeta());
                save("recoveredVideo", video);
                save("recoveredMetadata", meta);
                try {
                    byte[] record = bytes(resolver.openInputStream(child(u, "Snapshot.json")));
                    byte[] actual = bytes(resolver.openInputStream(video));
                    require(Arrays.equals(actual, asset("night")));
                    UUID restored = Snapshot.recover(record, actual);
                    require(prefs.edit().putString("restoredId", restored.toString()).commit());
                    require(restored.toString().equals(prefs.getString("restoredId", "")));
                    note("record_digest", digest(record));
                } catch (Exception e) { note("exception", e.getClass().getSimpleName()); }
                result("restored");
                return;
            }
            Uri movie = child(u, "Seed.mp4");
            verify(child(u, "Seed.json"), "{}".getBytes("UTF-8"));
            inspect(movie);
            identify(movie);
            if (!prefs.contains("external")) save("external", movie);
            save("treeMovie", movie);
            save("tree", u);
            if ((flags & WRITE) == 0 || !take(u, READ | WRITE)) { result("read_only"); return; }
            scratch(u);
            result("writable");
            return;
        }
        inspect(u);
        identify(u);
        boolean durable = take(u, READ);
        if (!prefs.contains("external") || durable) save("external", u);
        result(durable ? "persisted" : "temporary");
    }

    private void inspect(Uri u) throws Exception {
        verify(u, asset("bay"));
        try (ParcelFileDescriptor file = resolver.openFileDescriptor(u, "r")) {
            require(file.getStatSize() == asset("bay").length);
            android.system.Os.lseek(file.getFileDescriptor(), 0, android.system.OsConstants.SEEK_SET);
        }
        MediaExtractor extractor = new MediaExtractor();
        try {
            extractor.setDataSource(this, u, null);
            boolean audio = false, video = false;
            for (int j = 0; j < extractor.getTrackCount(); j++) {
                String mime = extractor.getTrackFormat(j).getString("mime");
                audio |= "audio/mp4a-latm".equals(mime);
                video |= "video/avc".equals(mime);
            }
            require(video && audio);
        } finally { extractor.release(); }
    }

    @Override protected void onActivityResult(int request, int code, Intent data) {
        super.onActivityResult(request, code, data);
        if (request == 8) { finish(); return; }
        Log.i("TDCStorage", nonce + " flags " + (data == null ? 0 : data.getFlags() & (READ | WRITE | PERSIST)));
        if (code != RESULT_OK || data == null || data.getData() == null) { result("cancelled"); return; }
        try { selected(data.getData(), data.getFlags()); }
        catch (FileNotFoundException | SecurityException | UnsupportedOperationException e) { result("unsupported"); }
        catch (Exception e) { result("error_" + e.getClass().getSimpleName()); }
    }
}
