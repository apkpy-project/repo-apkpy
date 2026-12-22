package apkpygame.android;

import android.app.Activity;
import android.content.Context;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Build;
import android.view.Display;
import android.view.Surface;

import apkpygame.core.Game;
import apkpygame.core.TiltReading;

/**
 * The phone's tilt for Input.tilt: the accelerometer, turned to the way the
 * screen is turned, as angles from where the phone was held when the game began
 * (or came back from the background): TiltReading. Steps of 0.05, sent only when
 * they change: each one goes into the game's journal.
 */
final class Tilt implements SensorEventListener {
    private static final double STEP = 0.05;

    private final Activity activity;
    private final SensorManager manager;
    private final Sensor sensor;
    private Game game;
    private final TiltReading reading = new TiltReading();
    private double sentX, sentY;

    Tilt(Activity activity) {
        this.activity = activity;
        manager = (SensorManager) activity.getSystemService(Context.SENSOR_SERVICE);
        sensor = manager == null ? null : manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
    }

    void start(Game game) {
        if (sensor == null || game == null) return;
        this.game = game;
        reading.reset();
        manager.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME);
    }

    void stop() {
        if (sensor != null) manager.unregisterListener(this);
        if (game != null) game.input.tilt(0, 0);              // back to level while away
        sentX = sentY = 0;
    }

    @SuppressWarnings("deprecation")
    private int rotation() {
        Display d = Build.VERSION.SDK_INT >= 30 ? activity.getDisplay() : activity.getWindowManager().getDefaultDisplay();
        return d == null ? Surface.ROTATION_0 : d.getRotation();
    }

    @Override public void onSensorChanged(SensorEvent e) {
        if (game == null) return;
        double ax = e.values[0], ay = e.values[1];
        double x, y;                                           // the reading on the screen: x right, y up
        switch (rotation()) {
            case Surface.ROTATION_90: x = -ay; y = ax; break;
            case Surface.ROTATION_180: x = -ax; y = -ay; break;
            case Surface.ROTATION_270: x = ay; y = -ax; break;
            default: x = ax; y = ay;
        }
        reading.read(x, y, e.values[2]);                       // z: out of the screen, whatever way it is turned
        double tx = reading.x(), ty = reading.y();
        if (Math.abs(tx - sentX) < STEP * 0.75 && Math.abs(ty - sentY) < STEP * 0.75) return;
        sentX = Math.round(tx / STEP) * STEP;
        sentY = Math.round(ty / STEP) * STEP;
        game.input.tilt(sentX, sentY);
    }

    @Override public void onAccuracyChanged(Sensor sensor, int accuracy) {
    }
}
