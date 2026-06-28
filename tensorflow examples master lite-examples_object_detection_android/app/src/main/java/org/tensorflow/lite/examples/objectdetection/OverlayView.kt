/*
 * Copyright 2022 The TensorFlow Authors. All Rights Reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *       http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package org.tensorflow.lite.examples.objectdetection

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.util.AttributeSet
import android.view.View
import androidx.core.content.ContextCompat
import java.util.LinkedList
import kotlin.math.max
import org.tensorflow.lite.task.vision.detector.Detection

class OverlayView(context: Context?, attrs: AttributeSet?) : View(context, attrs) {

    private var results: List<Detection> = LinkedList<Detection>()
    private var boxPaint = Paint()
    private var textBackgroundPaint = Paint()
    private var textPaint = Paint()

    private var scaleFactor: Float = 1f

    private var bounds = Rect()
    private var roadBoundaries: RoadBoundaries? = null

    init {
        initPaints()
    }

    fun clear() {
        textPaint.reset()
        textBackgroundPaint.reset()
        boxPaint.reset()
        roadBoundaries = null
        invalidate()
        initPaints()
    }

    fun setRoadBoundaries(boundaries: RoadBoundaries?) {
        roadBoundaries = boundaries
        postInvalidate()
    }

    fun getRoadBoundaries(): RoadBoundaries? {
        return roadBoundaries
    }

    private fun initPaints() {
        textBackgroundPaint.color = Color.BLACK
        textBackgroundPaint.style = Paint.Style.FILL
        textBackgroundPaint.textSize = 50f

        textPaint.color = Color.WHITE
        textPaint.style = Paint.Style.FILL
        textPaint.textSize = 50f

        boxPaint.color = ContextCompat.getColor(context!!, R.color.bounding_box_color)
        boxPaint.strokeWidth = 8F
        boxPaint.style = Paint.Style.STROKE
    }

    override fun draw(canvas: Canvas) {
        super.draw(canvas)

        // Draw road boundaries if available
        val rb = roadBoundaries
        if (rb != null) {
            val paint = Paint().apply {
                style = Paint.Style.FILL
                color = when (rb.risk) {
                    "critical" -> Color.RED
                    "warning" -> Color.YELLOW
                    else -> Color.GREEN
                }
                alpha = 50 // Semi-transparent
            }

            val boundaryPaint = Paint().apply {
                style = Paint.Style.STROKE
                strokeWidth = 8f
                color = paint.color
                pathEffect = android.graphics.DashPathEffect(floatArrayOf(20f, 10f), 0f)
            }

            val leftX = rb.leftBoundaryPct * width
            val rightX = rb.rightBoundaryPct * width
            val topY = height * 0.80f
            val bottomY = height.toFloat()

            // Draw safe path lane overlay
            canvas.drawRect(leftX, topY, rightX, bottomY, paint)

            // Draw boundary vertical dashed lines
            canvas.drawLine(leftX, topY, leftX, bottomY, boundaryPaint)
            canvas.drawLine(rightX, topY, rightX, bottomY, boundaryPaint)
        }

        for (result in results) {
            val boundingBox = result.boundingBox

            val top = boundingBox.top * scaleFactor
            val bottom = boundingBox.bottom * scaleFactor
            val left = boundingBox.left * scaleFactor
            val right = boundingBox.right * scaleFactor

            // Compute distance and risk using focal length geometry
            val objClass = result.categories.firstOrNull()?.label?.lowercase() ?: ""
            val realWidth = KNOWN_WIDTHS[objClass] ?: DEFAULT_KNOWN_WIDTH
            val bboxWidth = boundingBox.width()
            val rawDistance = if (bboxWidth > 0f) (realWidth * FOCAL_LENGTH) / bboxWidth / 100.0f else 2.0f
            val distance = maxOf(0.2f, rawDistance)
            val ttc = distance / 1.2f

            val risk = when {
                ttc < 1.0f || distance < 1.0f -> "critical"
                distance < 2.0f -> "danger"
                distance < 3.0f -> "warning"
                else -> "safe"
            }

            // Set paint color based on risk level
            val color = when (risk) {
                "critical" -> Color.RED
                "danger" -> Color.rgb(255, 165, 0) // Orange
                "warning" -> Color.YELLOW
                else -> Color.GREEN
            }

            boxPaint.color = color
            textPaint.color = color

            // Draw bounding box around detected objects
            val drawableRect = RectF(left, top, right, bottom)
            canvas.drawRect(drawableRect, boxPaint)

            // Create text to display alongside detected objects (label + score + distance)
            val scoreText = String.format("%.2f", result.categories[0].score)
            val distanceText = String.format("%.1fm", distance)
            val drawableText = "${result.categories[0].label} $scoreText $distanceText"

            // Draw rect behind display text
            textBackgroundPaint.getTextBounds(drawableText, 0, drawableText.length, bounds)
            val textWidth = bounds.width()
            val textHeight = bounds.height()
            canvas.drawRect(
                left,
                top,
                left + textWidth + Companion.BOUNDING_RECT_TEXT_PADDING,
                top + textHeight + Companion.BOUNDING_RECT_TEXT_PADDING,
                textBackgroundPaint
            )

            // Draw text for detected object
            canvas.drawText(drawableText, left, top + bounds.height(), textPaint)
        }
    }

    fun setResults(
      detectionResults: MutableList<Detection>,
      imageHeight: Int,
      imageWidth: Int,
    ) {
        results = detectionResults

        // PreviewView is in FILL_START mode. So we need to scale up the bounding box to match with
        // the size that the captured images will be displayed.
        scaleFactor = max(width * 1f / imageWidth, height * 1f / imageHeight)
    }

    companion object {
        private const val BOUNDING_RECT_TEXT_PADDING = 8
        private const val FOCAL_LENGTH = 600.0f
        private const val DEFAULT_KNOWN_WIDTH = 50.0f
        private val KNOWN_WIDTHS = mapOf(
            "person" to 45.0f,
            "car" to 180.0f,
            "chair" to 50.0f,
            "cell phone" to 8.0f,
            "bottle" to 8.0f,
            "tv" to 100.0f,
            "laptop" to 35.0f,
            "mouse" to 6.0f,
            "remote" to 5.0f,
            "keyboard" to 45.0f,
            "book" to 15.0f,
            "cup" to 8.0f,
            "face" to 14.3f
        )
    }
}
