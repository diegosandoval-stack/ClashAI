import android.os.SystemClock;
import android.view.InputDevice;
import android.view.InputEvent;
import android.view.MotionEvent;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.lang.reflect.Method;

/**
 * Toca la pantalla sin abrir un programa por toque, que es lo que hace {@code input tap} y en un celular lento tarda mucho.
 *
 * <p>Lee de la entrada líneas con los puntos que hay que tocar, en orden: {@code X Y X Y ...}. Tras cada línea escribe {@code ok MS}.
 * {@code InputManagerGlobal} es de Android 14 en adelante; antes estaba en {@code InputManager}.
 */
public final class Toques {
    private static final int APRETADO = 30;      // ms con el dedo puesto
    private static final int ENTRE = 90;         // ms entre la carta y la casilla: el juego tiene que haberla levantado

    public static void main(String[] args) throws Exception {
        Object manejador;
        try {
            manejador = Class.forName("android.hardware.input.InputManagerGlobal").getMethod("getInstance").invoke(null);
        } catch (ClassNotFoundException e) {
            manejador = Class.forName("android.hardware.input.InputManager").getMethod("getInstance").invoke(null);
        }
        Method mete = manejador.getClass().getMethod("injectInputEvent", InputEvent.class, int.class);
        System.out.println("listo");
        BufferedReader entrada = new BufferedReader(new InputStreamReader(System.in));
        for (String linea; (linea = entrada.readLine()) != null; ) {
            long t0 = SystemClock.uptimeMillis();
            String[] p = linea.trim().split(" ");
            boolean bien = p.length >= 2;
            for (int i = 0; i + 1 < p.length; i += 2) {
                if (i > 0) {
                    SystemClock.sleep(ENTRE);
                }
                float x = Float.parseFloat(p[i]);
                float y = Float.parseFloat(p[i + 1]);
                long abajo = SystemClock.uptimeMillis();
                bien &= toca(manejador, mete, MotionEvent.ACTION_DOWN, abajo, x, y);
                SystemClock.sleep(APRETADO);
                bien &= toca(manejador, mete, MotionEvent.ACTION_UP, abajo, x, y);
            }
            System.out.println((bien ? "ok " : "mal ") + (SystemClock.uptimeMillis() - t0));
        }
    }

    private static boolean toca(Object manejador, Method mete, int accion, long abajo, float x, float y) throws Exception {
        MotionEvent e = MotionEvent.obtain(abajo, SystemClock.uptimeMillis(), accion, x, y, accion == MotionEvent.ACTION_UP ? 0f : 1f,
                1f, 0, 1f, 1f, 0, 0);
        e.setSource(InputDevice.SOURCE_TOUCHSCREEN);
        try {
            return (Boolean) mete.invoke(manejador, e, 0);        // 0: sin esperar a que la aplicación conteste
        } finally {
            e.recycle();
        }
    }
}
