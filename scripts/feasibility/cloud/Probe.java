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

/** Isolated synthetic AVD only. Two packages, no network or storage permissions. */
public final class Probe extends Activity {
    static final String OWNER = "local.tdc.storage.owner", READER = "local.tdc.storage.reader";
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

    private void identify(Uri uri) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(uri.toString().getBytes("UTF-8"));
        StringBuilder hex = new StringBuilder();
        for (byte b : digest) hex.append(String.format(Locale.ROOT, "%02x", b & 255));
        Log.i("TDCStorage", nonce + " uri " + hex);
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
            if (command.equals("detached")) {
                detached();
                return;
            }
            init();
            runProbe();
        } catch (Exception e) { result("error_" + e.getClass().getSimpleName()); }
    }

    private Uri stored(String key) { return Uri.parse(prefs.getString(key, "")); }

    private void save(String key, Uri uri) throws Exception {
        require(prefs.edit().putString(key, uri.toString()).commit());
    }

    private void runProbe() throws Exception {
        if (command.equals("init") || command.startsWith("hold_") || command.startsWith("recover_")) {
            Transaction tx = new Transaction(root, asset("night"), asset("bay"));
            if (command.equals("init")) {
                tx.initialize();
                result("initialized");
            } else if (command.startsWith("hold_")) {
                String stage = command.substring(5);
                initial = stage.equals("media") ? asset("bay")[0] : (byte)'{';
                held = tx.interrupt(stage);
                require(held.getFD().valid());
                Log.i("TDCStorage", nonce + " pid " + android.os.Process.myPid());
                result("holding");
            } else {
                tx.recover(command.substring(8));
                result("active_only");
            }
            return;
        }
        switch (command) {
            case "scan": scan(); break;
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
                if (command.equals("accept")) {
                    require(movie.equals(getIntent().getData()));
                    if (!accessible(movie, asset("night"))) { result("denied"); break; }
                    require(!accessible(sidecar, ownedMeta()));
                    result(take(movie, READ) ? "persisted" : "temporary");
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
            case "check_item": case "check_external": {
                boolean item = command.equals("check_item");
                Uri u = stored(item ? "movie" : "external");
                result(persisted(u, READ) && accessible(u, asset(item ? "night" : "bay"))
                    ? "persisted" : "unavailable");
                break;
            }
            case "check_tree": {
                Uri tree = stored("tree");
                if (!persisted(tree, READ | WRITE)) { result("unavailable"); break; }
                try {
                    verify(stored("treeMovie"), asset("bay"));
                    scratch(tree);
                    result("writable");
                } catch (SecurityException | FileNotFoundException e) { result("unavailable"); }
                break;
            }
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
        try { verify(uri, expected); return true; }
        catch (SecurityException | FileNotFoundException e) { return false; }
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
        Log.i("TDCStorage", nonce + " flags " + (data == null ? 0 : data.getFlags() & (READ | WRITE | PERSIST)));
        if (code != RESULT_OK || data == null || data.getData() == null) { result("cancelled"); return; }
        try { selected(data.getData(), data.getFlags()); }
        catch (FileNotFoundException | SecurityException | UnsupportedOperationException e) { result("unsupported"); }
        catch (Exception e) { result("error_" + e.getClass().getSimpleName()); }
    }
}
