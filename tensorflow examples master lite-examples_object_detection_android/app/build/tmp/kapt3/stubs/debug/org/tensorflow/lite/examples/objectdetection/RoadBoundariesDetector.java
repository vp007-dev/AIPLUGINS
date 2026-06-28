package org.tensorflow.lite.examples.objectdetection;

@kotlin.Metadata(mv = {1, 9, 0}, k = 1, xi = 48, d1 = {"\u00004\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0010\u0006\n\u0000\n\u0002\u0010\t\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0016\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\b\u00c6\u0002\u0018\u00002\u00020\u0001B\u0007\b\u0002\u00a2\u0006\u0002\u0010\u0002J8\u0010\u0003\u001a\u00020\u00042\u0006\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\u00062\u0006\u0010\b\u001a\u00020\u00062\u0006\u0010\t\u001a\u00020\u00062\u0006\u0010\n\u001a\u00020\u00062\u0006\u0010\u000b\u001a\u00020\u0006H\u0002J\u000e\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000fJ0\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u000e\u001a\u00020\u000f2\u0006\u0010\u0012\u001a\u00020\u00132\u0006\u0010\u0014\u001a\u00020\u00132\u0006\u0010\u0015\u001a\u00020\u00132\u0006\u0010\u0016\u001a\u00020\u0013H\u0002\u00a8\u0006\u0017"}, d2 = {"Lorg/tensorflow/lite/examples/objectdetection/RoadBoundariesDetector;", "", "()V", "colorDistance", "", "r1", "", "g1", "b1", "r2", "g2", "b2", "detect", "Lorg/tensorflow/lite/examples/objectdetection/RoadBoundaries;", "bitmap", "Landroid/graphics/Bitmap;", "getAverageColor", "", "x1", "", "x2", "y1", "y2", "app_debug"})
public final class RoadBoundariesDetector {
    @org.jetbrains.annotations.NotNull()
    public static final org.tensorflow.lite.examples.objectdetection.RoadBoundariesDetector INSTANCE = null;
    
    private RoadBoundariesDetector() {
        super();
    }
    
    @org.jetbrains.annotations.NotNull()
    public final org.tensorflow.lite.examples.objectdetection.RoadBoundaries detect(@org.jetbrains.annotations.NotNull()
    android.graphics.Bitmap bitmap) {
        return null;
    }
    
    private final long[] getAverageColor(android.graphics.Bitmap bitmap, int x1, int x2, int y1, int y2) {
        return null;
    }
    
    private final double colorDistance(long r1, long g1, long b1, long r2, long g2, long b2) {
        return 0.0;
    }
}