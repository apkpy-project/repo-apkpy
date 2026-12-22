package apkpygame.android;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.AssetManager;
import android.os.Build;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.util.Log;

import apkpygame.core.Platform;
import apkpygame.core.render.RenderBackend;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;

/**
 * Android side of the core: the bundle is in the APK's assets under
 * {@code apkpygame/} (put there by game.aar), the store is the
 * SharedPreferences file "apkpygame" (the same one game_get/game_set read).
 */
final class AndroidPlatform implements Platform {
    static final String BUNDLE = "apkpygame/";
    static final String PREFS = "apkpygame";

    private final Context context;
    final CanvasBackend renderer = new CanvasBackend();
    /** Set when the game is drawn with OpenGL ES (GlGameView); textures are Bitmaps either way. */
    GlesBackend gles;
    final AndroidAudio audio;

    AndroidPlatform(Context context) {
        this.context = context.getApplicationContext();
        this.audio = new AndroidAudio(this.context.getAssets());
    }

    @Override public String language() {
        return java.util.Locale.getDefault().getLanguage();
    }

    @Override public AudioDevice audio() {
        return audio;
    }

    @Override public RenderBackend renderer() {
        return gles != null ? gles : renderer;
    }

    @Override public AssetSource assets() {
        return assets(context);
    }

    static AssetSource assets(Context context) {
        final AssetManager manager = context.getApplicationContext().getAssets();
        return new AssetSource() {
            @Override public byte[] read(String path) throws IOException {
                InputStream in = manager.open(BUNDLE + path);
                try {
                    ByteArrayOutputStream out = new ByteArrayOutputStream();
                    byte[] buffer = new byte[16384];
                    int n;
                    while ((n = in.read(buffer)) > 0) out.write(buffer, 0, n);
                    return out.toByteArray();
                } finally {
                    in.close();
                }
            }

            @Override public boolean exists(String path) {
                try {
                    manager.open(BUNDLE + path).close();
                    return true;
                } catch (IOException e) {
                    return false;
                }
            }
        };
    }

    @Override public SaveStore saves() {
        return new apkpygame.core.FileSaves(new java.io.File(context.getFilesDir(), "apkpygame/saves"), logger());
    }

    @Override public KeyValueStore store() {
        final SharedPreferences prefs = prefs(context);
        return new KeyValueStore() {
            @Override public String get(String key) {
                return prefs.getString(key, "");
            }

            @Override public void set(String key, String value) {
                prefs.edit().putString(key, value).apply();
            }
        };
    }

    static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    @Override public Logger logger() {
        return LOGGER;
    }

    private boolean vibrateRefused;

    /**
     * The motor, for a while (the vibrate action). It needs the VIBRATE permission, which ApkPy writes into
     * the manifest only for a game that vibrates. It says it is the app's own buzz, as a game's is: Android
     * would otherwise take a short one for touch feedback, and drop it on a phone with that switched off.
     */
    @SuppressWarnings("deprecation")
    @Override public void vibrate(int milliseconds) {
        try {
            Vibrator motor;
            if (Build.VERSION.SDK_INT >= 31) {
                VibratorManager manager = (VibratorManager) context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
                motor = manager == null ? null : manager.getDefaultVibrator();
            } else {
                motor = (Vibrator) context.getSystemService(Context.VIBRATOR_SERVICE);
            }
            if (motor == null || !motor.hasVibrator()) return;
            if (Build.VERSION.SDK_INT >= 33) {
                motor.vibrate(VibrationEffect.createOneShot(milliseconds, VibrationEffect.DEFAULT_AMPLITUDE),
                        VibrationAttributes.createForUsage(VibrationAttributes.USAGE_MEDIA));
            } else if (Build.VERSION.SDK_INT >= 26) {
                motor.vibrate(VibrationEffect.createOneShot(milliseconds, VibrationEffect.DEFAULT_AMPLITUDE));
            } else {
                motor.vibrate(milliseconds);
            }
        } catch (SecurityException refused) {
            if (!vibrateRefused) LOGGER.warn("G3050 vibrate: the app has no VIBRATE permission (rebuild it with apkpy)");
            vibrateRefused = true;
        } catch (RuntimeException unavailable) {
            // a phone whose motor will not answer: the game goes on still
        }
    }

    static final Logger LOGGER = new Logger() {
        @Override public void info(String message) {
            Log.i("apkpygame", message);
        }

        @Override public void warn(String message) {
            Log.w("apkpygame", message);
        }

        @Override public void error(String message, Throwable error) {
            Log.e("apkpygame", message, error);
        }
    };
}
