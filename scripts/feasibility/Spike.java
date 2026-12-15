// Disposable API 36 AVD only. Never link to the app or expose to a LAN.
package local.tdc.spike;

import android.app.Activity;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.MediaStore;
import android.content.res.AssetFileDescriptor;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.media.MediaMetadataRetriever;
import android.os.*;
import android.os.storage.*;
import android.util.Log;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.*;
import java.util.UUID;

public class Spike extends Activity {
    static final Uri URI = Uri.parse("content://local.tdc.spike.clip/bay.mp4");
    static final String PLAYER = "local.household.tvprobe";
    static final String TAG = "TDCSpike";
    static final int READ = Intent.FLAG_GRANT_READ_URI_PERMISSION;
    static final int CHUNK = 65536;
    static final String[] ROWS = {"video", "moviesJson", "downloadsJson", "downloadsVideo"};
    private volatile ServerSocket listener;
    private volatile Socket active;

    static volatile File verifiedClip;
    static FileOutputStream interrupted;

    static File volume(Context c) {
        File[] dirs = c.getExternalFilesDirs(null);
        for (File dir : dirs) {
            if (dir != null && Environment.isExternalStorageRemovable(dir)
                    && Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState(dir))) return dir;
        }
        throw new IllegalStateException("No mounted removable fixture volume");
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        String action = getIntent().getAction();
        if ("hold".equals(action)) {
            try {
                File part = new File(volume(this), "stage/eject.partial");
                if (!part.createNewFile()) throw new IOException();
                interrupted = new FileOutputStream(part);
                interrupted.write(new byte[CHUNK]);
                interrupted.getFD().sync();
                Log.i(TAG, "open stage synced=" + CHUNK);
            } catch (IOException e) { Log.i(TAG, "stage open failed " + e.getClass().getSimpleName()); }
            return;
        }
        if ("detached".equals(action)) {
            if (interrupted == null) {
                Log.i(TAG, "writer state lost");
            } else {
                try (FileOutputStream out = interrupted) {
                    out.write(new byte[CHUNK]);
                    out.getFD().sync();
                    Log.i(TAG, "detached write synced");
                } catch (IOException e) {
                    Log.i(TAG, "detached write failed " + e.getClass().getSimpleName());
                } finally { interrupted = null; }
            }
        }
        if ("remount".equals(action)) {
            File root = volume(this);
            File part = new File(root, "stage/eject.partial");
            Log.i(TAG, "remounted partial bytes=" + (part.exists() ? part.length() : -1)
                    + " ready count=" + new File(root, "ready").list().length);
        }
        if ("restart".equals(action) || "remount".equals(action) || "detached".equals(action)) {
            checkRows(this, getSharedPreferences("rows", MODE_PRIVATE).getAll(), action);
            return;
        }
        if ("observe".equals(action) || "afterInstall".equals(action) || "offer".equals(action)) {
            Intent test = new Intent(action).setClassName("local.tdc.observer", Observer.class.getName());
            // Only "offer" grants access, and only to the owner's synthetic video.
            getSharedPreferences("rows", MODE_PRIVATE).getAll().forEach((key, value) ->
                    test.putExtra(key, value.toString()));
            if ("offer".equals(action)) {
                test.setData(Uri.parse(test.getStringExtra("video")));
                test.addFlags(READ | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                        | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
            }
            try { startActivity(test); }
            catch (SecurityException e) { Log.i(TAG, "grant offer denied"); }
            return;
        }
        if ("ownerReinstalled".equals(action)) {
            Log.i(TAG, "reinstalled owner cached rows=" + getSharedPreferences("rows", MODE_PRIVATE)
                    .getAll().size() + " private clip=" + new File(volume(this), "ready/bay.mp4").exists());
            checkRows(this, readExtras(getIntent()), "ownerReinstalled");
            return;
        }
        if ("media".equals(action)) {
            try { mediaStore(); }
            catch (Exception e) { Log.i(TAG, "media failed " + e.getClass().getSimpleName()); }
            return;
        }
        if ("revoke".equals(action)) {
            revokeUriPermission(PLAYER, URI, READ);
            Log.i(TAG, "read grant revoked");
            return;
        }
        if ("grant".equals(action)) {
            grantUriPermission(PLAYER, URI, READ);
            Log.i(TAG, "read grant issued");
            return;
        }
        for (StorageVolume v : getSystemService(StorageManager.class).getStorageVolumes()) {
            Log.i(TAG, "primary=" + v.isPrimary() + " removable=" + v.isRemovable()
                + " emulated=" + v.isEmulated() + " state=" + v.getState());
        }
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        Log.i(TAG, "tree resolver=" + (picker.resolveActivity(getPackageManager()) != null)
            + " persisted=" + getContentResolver().getPersistedUriPermissions().size());
        if ("tree".equals(action)) {
            try { startActivityForResult(picker, 1); }
            catch (ActivityNotFoundException ex) { Log.i(TAG, "tree ActivityNotFoundException"); }
            return;
        }
        if ("receive".equals(action)) {
            try {
                ServerSocket server = new ServerSocket(18452, 1, InetAddress.getByName("127.0.0.1"));
                server.setSoTimeout(60000);
                listener = server;
                new Thread(() -> serve(server)).start();
            } catch (IOException e) { Log.i(TAG, "bind failed"); }
        }
    }

    // Separate probe of an owned MediaStore row on the disposable secondary volume.
    void mediaStore() throws Exception {
        StorageVolume v = getSystemService(StorageManager.class).getStorageVolume(verifiedClip);
        if (v == null || !v.isRemovable() || v.getMediaStoreVolumeName() == null) return;
        ContentResolver resolver = getContentResolver();
        ContentValues values = new ContentValues();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME, "fixture-" + UUID.randomUUID() + ".mp4");
        values.put(MediaStore.MediaColumns.MIME_TYPE, "video/mp4");
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, "Movies/ProbeA");
        values.put(MediaStore.MediaColumns.IS_PENDING, 1);
        Uri row = resolver.insert(MediaStore.Video.Media.getContentUri(v.getMediaStoreVolumeName()), values);
        try (FileInputStream in = new FileInputStream(verifiedClip);
                OutputStream out = resolver.openOutputStream(row)) {
            in.transferTo(out);
        }
        values.clear();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME, "renamed-" + UUID.randomUUID() + ".mp4");
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, "Movies/ProbeB");
        values.put(MediaStore.MediaColumns.IS_PENDING, 0);
        int updated = resolver.update(row, values, null, null);
        try (Cursor c = resolver.query(row, new String[]{MediaStore.MediaColumns.DISPLAY_NAME,
                MediaStore.MediaColumns.RELATIVE_PATH, MediaStore.MediaColumns.SIZE}, null, null, null)) {
            Log.i(TAG, "MediaStore updated=" + updated + " renamed and moved=" +
                (c.moveToFirst() && c.getString(0).equals(values.getAsString(MediaStore.MediaColumns.DISPLAY_NAME))
                 && c.getString(1).equals("Movies/ProbeB/") && c.getLong(2) == verifiedClip.length()));
        }
        try (InputStream input = new FileInputStream(verifiedClip)) {
            remember("video", row, digest(input));
        }
        String volumeName = v.getMediaStoreVolumeName();
        extraRow("moviesJson", MediaStore.Files.getContentUri(volumeName), "Movies/ProbeB", false);
        Uri downloads = MediaStore.Downloads.getContentUri(volumeName);
        extraRow("downloadsJson", downloads, "Download/Probe", false);
        extraRow("downloadsVideo", downloads, "Download/Probe", true);
    }

    void extraRow(String label, Uri collection, String folder, boolean video) {
        ContentResolver resolver = getContentResolver();
        ContentValues values = new ContentValues();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME,
                "fixture-" + UUID.randomUUID() + (video ? ".mp4" : ".json"));
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, folder);
        values.put(MediaStore.MediaColumns.MIME_TYPE, video ? "video/mp4" : "application/json");
        values.put(MediaStore.MediaColumns.IS_PENDING, 1);
        byte[] bytes = "{\"synthetic\":true}".getBytes(StandardCharsets.UTF_8);
        try {
            Uri row = resolver.insert(collection, values);
            if (row == null) throw new IOException();
            try (InputStream source = video ? new FileInputStream(verifiedClip) : new ByteArrayInputStream(bytes);
                    OutputStream out = resolver.openOutputStream(row)) {
                source.transferTo(out);
            }
            values.clear();
            values.put(MediaStore.MediaColumns.IS_PENDING, 0);
            if (resolver.update(row, values, null, null) != 1) throw new IOException();
            try (Cursor c = resolver.query(row, new String[]{MediaStore.MediaColumns.RELATIVE_PATH},
                    null, null, null)) {
                Log.i(TAG, label + " expected folder=" +
                        (c != null && c.moveToFirst() && (folder + "/").equals(c.getString(0))));
            }
            try (InputStream source = video ? new FileInputStream(verifiedClip) : new ByteArrayInputStream(bytes)) {
                remember(label, row, digest(source));
            }
        } catch (Exception e) {
            Log.i(TAG, label + " write failed " + e.getClass().getSimpleName());
        }
    }

    static String digest(InputStream input) throws Exception {
        MessageDigest hash = MessageDigest.getInstance("SHA-256");
        byte[] buffer = new byte[CHUNK];
        for (int n; (n = input.read(buffer)) != -1;) hash.update(buffer, 0, n);
        return java.util.Base64.getEncoder().encodeToString(hash.digest());
    }

    void remember(String label, Uri uri, String expected) throws IOException {
        if (!getSharedPreferences("rows", MODE_PRIVATE).edit().putString(label, uri.toString())
                .putString(label + "Digest", expected).commit()) throw new IOException();
    }

    static void checkRows(Context context, java.util.Map<String, ?> records, String stage) {
        for (String label : ROWS) {
            if (!records.containsKey(label)) continue;
            Uri row = Uri.parse((String)records.get(label));
            if (!"content".equals(row.getScheme()) || !"media".equals(row.getAuthority())) continue;
            try (InputStream in = context.getContentResolver().openInputStream(row)) {
                Log.i(TAG, stage + " " + label + " digest=" +
                        digest(in).equals(records.get(label + "Digest")));
            } catch (Exception e) {
                Log.i(TAG, stage + " " + label + " unavailable " + e.getClass().getSimpleName());
            }
        }
    }

    static java.util.Map<String, String> readExtras(Intent intent) {
        java.util.Map<String, String> rows = new java.util.HashMap<>();
        for (String key : ROWS) {
            if (!intent.hasExtra(key)) continue;
            rows.put(key, intent.getStringExtra(key));
            rows.put(key + "Digest", intent.getStringExtra(key + "Digest"));
        }
        return rows;
    }

    // Same fixture code, distinct package without media permissions.
    public static class Observer extends Activity {
        @Override public void onCreate(Bundle state) {
            super.onCreate(state);
            SharedPreferences saved = getSharedPreferences("references", MODE_PRIVATE);
            String action = getIntent().getAction();
            if ("returnRefs".equals(action)) {
                // Supply the original strings to the freshly reinstalled owner without a grant.
                Intent back = new Intent("ownerReinstalled").setClassName("local.tdc.spike", Spike.class.getName());
                saved.getAll().forEach((key, value) -> back.putExtra(key, value.toString()));
                startActivity(back);
                finish();
                return;
            }
            if ("observe".equals(action) || "afterInstall".equals(action)) {
                SharedPreferences.Editor editor = saved.edit();
                readExtras(getIntent()).forEach(editor::putString);
                editor.commit();
            }
            if ("offer".equals(action)) {
                Uri row = getIntent().getData();
                if (row != null && row.toString().equals(saved.getString("video", null))) {
                    try {
                        getContentResolver().takePersistableUriPermission(row,
                                READ | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                    } catch (SecurityException e) { Log.i(TAG, "take grant denied"); }
                }
            }
            String label = "observe".equals(action) ? "observer" : action;
            Log.i(TAG, label + " persisted=" + getContentResolver().getPersistedUriPermissions().size());
            for (UriPermission grant : getContentResolver().getPersistedUriPermissions()) {
                Log.i(TAG, label + " read=" + grant.isReadPermission() + " write=" + grant.isWritePermission());
            }
            checkRows(this, saved.getAll(), label);
            finish();
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        Log.i(TAG, "tree result=" + result + " hasData=" + (data != null));
        if (result == RESULT_OK && data != null && data.getData() != null) {
            int flags = data.getFlags() & (READ | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            try {
                getContentResolver().takePersistableUriPermission(data.getData(), flags);
                Log.i(TAG, "persisted flags=" + flags);
            } catch (SecurityException ex) { Log.i(TAG, "persist denied"); }
        }
    }

    @Override protected void onStop() {
        super.onStop();
        try { if (listener != null) listener.close(); } catch (IOException ignored) {}
        try { if (active != null) active.close(); } catch (IOException ignored) {}
        Log.i(TAG, "stopped");
    }

    void serve(ServerSocket server) {
        try (ServerSocket guard = server) {
            File root = volume(this);
            File stage = new File(root, "stage");
            File ready = new File(root, "ready");
            if (!stage.mkdir() || !ready.mkdir()) throw new IOException();
            Log.i(TAG, "sink removable=" + Environment.isExternalStorageRemovable(root)
                + " usable=" + root.getUsableSpace());
            String token = UUID.randomUUID().toString();
            Files.write(new File(getFilesDir(), "session").toPath(), token.getBytes(StandardCharsets.US_ASCII));
            long end = SystemClock.elapsedRealtime() + 90000;
            for (int i = 0; i < 12 && SystemClock.elapsedRealtime() < end; i++) {
                try (Socket client = server.accept()) {
                    active = client;
                    if (server.isClosed()) break;
                    client.setSoTimeout(5000);
                    int status = receive(client.getInputStream(), token, stage, ready, end);
                    Log.i(TAG, "status=" + status + " staged=" + stage.list().length
                            + " ready=" + ready.list().length);
                    client.getOutputStream().write(("HTTP/1.1 " + status
                        + " Probe\r\nConnection: close\r\nContent-Length: 0\r\n\r\n").getBytes(StandardCharsets.US_ASCII));
                } catch (IOException e) {
                    if (server.isClosed() || e instanceof SocketTimeoutException) break;
                    Log.i(TAG, "interrupted");
                }
            }
        } catch (Exception e) { Log.i(TAG, "closed " + e.getClass().getSimpleName()); }
    }

    // Only the fixture client's fixed, single-request HTTP subset. No general HTTP parser.
    static String line(InputStream in) throws IOException {
        StringBuilder text = new StringBuilder();
        while (text.length() < 128) {
            int b = in.read();
            if (b == 13 && in.read() == 10) return text.toString();
            if (b < 32 || b > 126) throw new IOException();
            text.append((char)b);
        }
        throw new IOException();
    }

    int receive(InputStream in, String token, File stage, File ready, long end) throws Exception {
        if (!line(in).equals("PUT /fixture HTTP/1.1")) return 404;
        if (!line(in).equals("Host: localhost")) return 400;
        if (!line(in).equals("Authorization: Bearer " + token)) return 403;
        String size = line(in);
        String sha = line(in);
        if (!size.matches("Content-Length: [1-9][0-9]{0,7}")
                || !sha.matches("X-SHA256: [a-f0-9]{64}") || !line(in).isEmpty()) return 400;
        int length = Integer.parseInt(size.substring(16));
        if (length > 40000000 || length + 1048576 > stage.getUsableSpace()) return 413;
        File part = File.createTempFile("job", ".partial", stage);
        byte[] buffer = new byte[CHUNK];
        int left = length;
        try (FileOutputStream out = new FileOutputStream(part)) {
            while (left > 0) {
                int n = in.read(buffer, 0, Math.min(buffer.length, left));
                if (n < 0) return 400;
                if (SystemClock.elapsedRealtime() >= end || listener.isClosed()) return 408;
                out.write(buffer, 0, n);
                left -= n;
            }
            out.getFD().sync();
        }
        MessageDigest hash = MessageDigest.getInstance("SHA-256");
        try (FileInputStream file = new FileInputStream(part)) {
            for (int n; (n = file.read(buffer)) != -1;) hash.update(buffer, 0, n);
        }
        StringBuilder actual = new StringBuilder("X-SHA256: ");
        for (byte b : hash.digest()) actual.append(String.format("%02x", b & 255));
        if (!actual.toString().equals(sha)) return 422;
        if (listener.isClosed() || SystemClock.elapsedRealtime() >= end) return 408;
        File target = new File(ready, length > 1000000 ? "bulk" : "bay.mp4");
        if (target.exists()) return 409;
        Files.move(part.toPath(), target.toPath());
        if (length < 1000000) {
            verifiedClip = target;
            MediaExtractor extractor = new MediaExtractor();
            try (FileInputStream file = new FileInputStream(target);
                    MediaMetadataRetriever meta = new MediaMetadataRetriever()) {
                extractor.setDataSource(file.getFD());
                for (int i = 0; i < extractor.getTrackCount(); i++)
                    Log.i(TAG, "track=" + extractor.getTrackFormat(i).getString(MediaFormat.KEY_MIME));
                meta.setDataSource(file.getFD());
                Log.i(TAG, "duration=" + meta.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION) + " size=" + meta.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH)
                    + "x" + meta.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT) + " thumbnail="
                    + (meta.getScaledFrameAtTime(1000000, MediaMetadataRetriever.OPTION_CLOSEST_SYNC, 160, 90) != null));
            } finally { extractor.release(); }
        }
        Log.i(TAG, "verified bytes=" + length + " buffer=" + buffer.length);
        return 201;
    }

    public static class Clip extends ContentProvider {
        @Override public boolean onCreate() { return true; }
        @Override public String getType(Uri uri) { return "video/mp4"; }
        @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
            if (!uri.equals(URI) || !"r".equals(mode)) throw new FileNotFoundException();
            File clip = verifiedClip;
            if (clip == null) throw new FileNotFoundException();
            ParcelFileDescriptor fd = ParcelFileDescriptor.open(clip, ParcelFileDescriptor.MODE_READ_ONLY);
            Log.i(TAG, "external clip opened bytes=" + fd.getStatSize());
            return fd;
        }
        @Override public AssetFileDescriptor openAssetFile(Uri uri, String mode) throws FileNotFoundException {
            ParcelFileDescriptor fd = openFile(uri, mode);
            return new AssetFileDescriptor(fd, 0, fd.getStatSize());
        }
        @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
        @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
        @Override public int delete(Uri u, String s, String[] a) { throw new UnsupportedOperationException(); }
        @Override public int update(Uri u, ContentValues v, String s, String[] a) { throw new UnsupportedOperationException(); }
    }
}
