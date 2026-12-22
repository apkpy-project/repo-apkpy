package apkpygame.core;

/**
 * The phone's tilt worked out from its accelerometer, for Input.tilt (Android's Tilt reads the sensor and sends
 * what this says). It measures angles from where the phone was held at the first reading, not the reading itself:
 * gravity along the screen is the sine of how upright the phone is, and a sine hardly grows past 60 degrees. A
 * phone held up could then lean no further "down" (a marble rolled up and sideways, never down). An angle turns as
 * much one way as the other, however the phone is held.
 */
public final class TiltReading {
    /** How far, in radians, counts as all the way: 25 degrees. */
    public static final double FULL = Math.toRadians(25);
    /** The hand shakes a little: each reading moves the angles this much of the way to it. */
    static final double SMOOTH = 0.3;

    private boolean started;
    private double baseSide, baseForward, side, forward;

    /** From the next reading on, the phone as it is then is level. */
    public void reset() {
        started = false;
    }

    /** A reading of gravity on the screen's axes (any unit): x to the right, y up the screen, z out of it. */
    public void read(double x, double y, double z) {
        double s = Math.atan2(x, Math.hypot(y, z));            // leaning sideways: -90..90 degrees
        double f = Math.atan2(y, z);                           // how upright: 0 flat, 90 standing up, past it after
        if (!started) {
            baseSide = side = s;
            baseForward = forward = f;
            started = true;
            return;
        }
        side += (s - side) * SMOOTH;
        forward += turn(f - forward) * SMOOTH;
    }

    /** -1..1: the right edge down (the reading leans left, x falls). */
    public double x() {
        return started ? clamp(-(side - baseSide) / FULL) : 0;
    }

    /** -1..1: the bottom edge down, so the phone stands more upright (the reading leans up the screen). */
    public double y() {
        return started ? clamp(turn(forward - baseForward) / FULL) : 0;
    }

    /** An angle as the shortest turn, -pi..pi (a phone turned face down goes on from 180 to -180). */
    static double turn(double a) {
        while (a > Math.PI) a -= 2 * Math.PI;
        while (a < -Math.PI) a += 2 * Math.PI;
        return a;
    }

    private static double clamp(double v) {
        return Math.max(-1, Math.min(1, v));
    }
}
