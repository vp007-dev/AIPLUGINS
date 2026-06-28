package org.tensorflow.lite.examples.objectdetection

import android.graphics.Bitmap
import android.graphics.Color

data class RoadBoundaries(
    val guidance: String,
    val risk: String,
    val leftBoundaryPct: Float,  // 0.0 to 1.0 representing where the left boundary is
    val rightBoundaryPct: Float  // 0.0 to 1.0 representing where the right boundary is
)

object RoadBoundariesDetector {
    fun detect(bitmap: Bitmap): RoadBoundaries {
        val width = bitmap.width
        val height = bitmap.height
        
        // Sample road color at bottom center (e.g. y: 90% to 95%, x: 45% to 55%)
        val sampleY1 = (height * 0.90f).toInt()
        val sampleY2 = (height * 0.95f).toInt()
        val sampleX1 = (width * 0.45f).toInt()
        val sampleX2 = (width * 0.55f).toInt()
        
        var sumR = 0L
        var sumG = 0L
        var sumB = 0L
        var count = 0
        
        for (y in sampleY1 until sampleY2) {
            for (x in sampleX1 until sampleX2) {
                if (x in 0 until width && y in 0 until height) {
                    val pixel = bitmap.getPixel(x, y)
                    sumR += Color.red(pixel)
                    sumG += Color.green(pixel)
                    sumB += Color.blue(pixel)
                    count++
                }
            }
        }
        
        if (count == 0) return RoadBoundaries("Centered on road", "safe", 0.0f, 1.0f)
        
        val refR = sumR / count
        val refG = sumG / count
        val refB = sumB / count
        
        // Scan horizontally at y: 90% to check left and right columns
        val scanY = (height * 0.90f).toInt()
        val numSectors = 10
        val sectorWidth = width / numSectors
        
        var leftBoundary = 0
        var rightBoundary = numSectors - 1
        
        // Color distance threshold (Euclidean distance in RGB space)
        val threshold = 40.0
        
        // Scan from center (sector 4) to left
        for (s in 4 downTo 0) {
            val sx1 = s * sectorWidth
            val sx2 = (s + 1) * sectorWidth
            val avgColor = getAverageColor(bitmap, sx1, sx2, scanY - 5, scanY + 5)
            if (colorDistance(refR, refG, refB, avgColor[0], avgColor[1], avgColor[2]) > threshold) {
                leftBoundary = s
                break
            }
        }
        
        // Scan from center (sector 5) to right
        for (s in 5 until numSectors) {
            val sx1 = s * sectorWidth
            val sx2 = (s + 1) * sectorWidth
            val avgColor = getAverageColor(bitmap, sx1, sx2, scanY - 5, scanY + 5)
            if (colorDistance(refR, refG, refB, avgColor[0], avgColor[1], avgColor[2]) > threshold) {
                rightBoundary = s
                break
            }
        }
        
        // Assess risk based on boundary proximity to the center (sectors 4 & 5)
        val leftDist = 4 - leftBoundary
        val rightDist = rightBoundary - 5
        
        var risk = "safe"
        var guidance = "Centered on road"
        
        if (leftBoundary >= 4 || rightBoundary <= 5) {
            risk = "critical"
            guidance = "Critically close to road boundary!"
        } else if (leftBoundary >= 3 || rightBoundary <= 6) {
            risk = "warning"
            guidance = "Getting close to road boundary. Be careful."
        }
        
        return RoadBoundaries(
            guidance = guidance,
            risk = risk,
            leftBoundaryPct = leftBoundary.toFloat() / numSectors,
            rightBoundaryPct = (rightBoundary + 1).toFloat() / numSectors
        )
    }
    
    private fun getAverageColor(bitmap: Bitmap, x1: Int, x2: Int, y1: Int, y2: Int): LongArray {
        val width = bitmap.width
        val height = bitmap.height
        var sumR = 0L
        var sumG = 0L
        var sumB = 0L
        var count = 0
        for (y in y1 until y2) {
            for (x in x1 until x2) {
                if (x in 0 until width && y in 0 until height) {
                    val pixel = bitmap.getPixel(x, y)
                    sumR += Color.red(pixel)
                    sumG += Color.green(pixel)
                    sumB += Color.blue(pixel)
                    count++
                }
            }
        }
        if (count == 0) return longArrayOf(0, 0, 0)
        return longArrayOf(sumR / count, sumG / count, sumB / count)
    }
    
    private fun colorDistance(r1: Long, g1: Long, b1: Long, r2: Long, g2: Long, b2: Long): Double {
        val dr = r1 - r2
        val dg = g1 - g2
        val db = b1 - b2
        return Math.sqrt((dr * dr + dg * dg + db * db).toDouble())
    }
}
