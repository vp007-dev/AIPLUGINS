/*
 * Copyright 2022 The TensorFlow Authors. All Rights Reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *             http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package org.tensorflow.lite.examples.objectdetection

import android.content.Context
import android.graphics.Bitmap
import android.graphics.RectF
import android.os.SystemClock
import android.util.Log
import org.tensorflow.lite.Interpreter
import org.tensorflow.lite.gpu.CompatibilityList
import org.tensorflow.lite.support.image.ImageProcessor
import org.tensorflow.lite.support.image.TensorImage
import org.tensorflow.lite.support.image.ops.ResizeOp
import org.tensorflow.lite.support.common.ops.NormalizeOp
import org.tensorflow.lite.support.image.ops.Rot90Op
import org.tensorflow.lite.support.label.Category
import org.tensorflow.lite.task.core.BaseOptions
import org.tensorflow.lite.task.vision.detector.Detection
import org.tensorflow.lite.task.vision.detector.ObjectDetector

class ObjectDetectorHelper(
  var threshold: Float = 0.5f,
  var numThreads: Int = 2,
  var maxResults: Int = 3,
  var currentDelegate: Int = 0,
  var currentModel: Int = 0,
  val context: Context,
  val objectDetectorListener: DetectorListener?
) {

    // For this example this needs to be a var so it can be reset on changes. If the ObjectDetector
    // will not change, a lazy val would be preferable.
    private var objectDetector: ObjectDetector? = null
    private var interpreter: Interpreter? = null

    init {
        setupObjectDetector()
    }

    fun clearObjectDetector() {
        objectDetector = null
        interpreter?.close()
        interpreter = null
    }

    // Initialize the object detector using current settings on the
    // thread that is using it. CPU and NNAPI delegates can be used with detectors
    // that are created on the main thread and used on a background thread, but
    // the GPU delegate needs to be used on the thread that initialized the detector
    fun setupObjectDetector() {
        if (currentModel == MODEL_YOLO11N) {
            try {
                val modelFile = org.tensorflow.lite.support.common.FileUtil.loadMappedFile(context, "yolo11n.tflite")
                val interpreterOptions = Interpreter.Options()
                interpreterOptions.setNumThreads(numThreads)
                when (currentDelegate) {
                    DELEGATE_GPU -> {
                        if (CompatibilityList().isDelegateSupportedOnThisDevice) {
                            val delegateOptions = org.tensorflow.lite.gpu.GpuDelegate.Options()
                            val gpuDelegate = org.tensorflow.lite.gpu.GpuDelegate(delegateOptions)
                            interpreterOptions.addDelegate(gpuDelegate)
                        } else {
                            objectDetectorListener?.onError("GPU is not supported on this device")
                        }
                    }
                    DELEGATE_NNAPI -> {
                        interpreterOptions.setUseNNAPI(true)
                    }
                }
                interpreter = Interpreter(modelFile, interpreterOptions)
            } catch (e: Exception) {
                objectDetectorListener?.onError("YOLO11n failed to initialize: " + e.message)
                Log.e("Test", "YOLO11n failed with error: " + e.message)
            }
            return
        }

        // Create the base options for the detector using specifies max results and score threshold
        val optionsBuilder =
            ObjectDetector.ObjectDetectorOptions.builder()
                .setScoreThreshold(threshold)
                .setMaxResults(maxResults)

        // Set general detection options, including number of used threads
        val baseOptionsBuilder = BaseOptions.builder().setNumThreads(numThreads)

        // Use the specified hardware for running the model. Default to CPU
        when (currentDelegate) {
            DELEGATE_CPU -> {
                // Default
            }
            DELEGATE_GPU -> {
                if (CompatibilityList().isDelegateSupportedOnThisDevice) {
                    baseOptionsBuilder.useGpu()
                } else {
                    objectDetectorListener?.onError("GPU is not supported on this device")
                }
            }
            DELEGATE_NNAPI -> {
                baseOptionsBuilder.useNnapi()
            }
        }

        optionsBuilder.setBaseOptions(baseOptionsBuilder.build())

        val modelName =
            when (currentModel) {
                MODEL_MOBILENETV1 -> "mobilenetv1.tflite"
                MODEL_EFFICIENTDETV0 -> "efficientdet-lite0.tflite"
                MODEL_EFFICIENTDETV1 -> "efficientdet-lite1.tflite"
                MODEL_EFFICIENTDETV2 -> "efficientdet-lite2.tflite"
                else -> "mobilenetv1.tflite"
            }

        try {
            objectDetector =
                ObjectDetector.createFromFileAndOptions(context, modelName, optionsBuilder.build())
        } catch (e: IllegalStateException) {
            objectDetectorListener?.onError(
                "Object detector failed to initialize. See error logs for details"
            )
            Log.e("Test", "TFLite failed to load model with error: " + e.message)
        }
    }

    fun detect(image: Bitmap, imageRotation: Int) {
        if (currentModel == MODEL_YOLO11N) {
            if (interpreter == null) {
                setupObjectDetector()
            }
            if (interpreter == null) return

            var inferenceTime = SystemClock.uptimeMillis()

            // Preprocess raw image for YOLO11n (Float32, normalized to [0, 1] range)
            val imageProcessor = ImageProcessor.Builder()
                .add(ResizeOp(640, 640, ResizeOp.ResizeMethod.BILINEAR))
                .add(Rot90Op(-imageRotation / 90))
                .add(NormalizeOp(0.0f, 255.0f))
                .build()

            val floatTensorImage = TensorImage(org.tensorflow.lite.DataType.FLOAT32)
            floatTensorImage.load(image)
            val processedImage = imageProcessor.process(floatTensorImage)

            // Allocate output float array of shape [1, 84, 8400]
            val outputArray = Array(1) { Array(84) { FloatArray(8400) } }

            try {
                interpreter?.run(processedImage.buffer, outputArray)
            } catch (e: Exception) {
                objectDetectorListener?.onError("YOLO11n inference failed: " + e.message)
                return
            }

            inferenceTime = SystemClock.uptimeMillis() - inferenceTime

            // Post-process YOLO outputs
            var maxCoordVal = 0.0f
            for (i in 0 until 8400) {
                for (j in 0 until 4) {
                    val valAbs = Math.abs(outputArray[0][j][i])
                    if (valAbs > maxCoordVal) {
                        maxCoordVal = valAbs
                    }
                }
            }
            val isNormalized = maxCoordVal <= 1.01f

            val rotatedWidth = if (imageRotation % 180 == 90) image.height else image.width
            val rotatedHeight = if (imageRotation % 180 == 90) image.width else image.height
            val scaleX = if (isNormalized) rotatedWidth.toFloat() else (rotatedWidth.toFloat() / 640f)
            val scaleY = if (isNormalized) rotatedHeight.toFloat() else (rotatedHeight.toFloat() / 640f)

            val rawDetections = mutableListOf<Detection>()
            for (i in 0 until 8400) {
                var maxClassScore = 0.0f
                var maxClassIndex = -1
                for (c in 0 until 80) {
                    val score = outputArray[0][4 + c][i]
                    if (score > maxClassScore) {
                        maxClassScore = score
                        maxClassIndex = c
                    }
                }

                if (maxClassScore >= threshold) {
                    val cx = outputArray[0][0][i] * scaleX
                    val cy = outputArray[0][1][i] * scaleY
                    val w = outputArray[0][2][i] * scaleX
                    val h = outputArray[0][3][i] * scaleY

                    val left = cx - w / 2f
                    val top = cy - h / 2f
                    val right = cx + w / 2f
                    val bottom = cy + h / 2f

                    val rect = RectF(left, top, right, bottom)
                    val category = Category(COCO_LABELS.getOrElse(maxClassIndex) { "Unknown" }, maxClassScore)
                    rawDetections.add(Detection.create(rect, listOf(category)))
                }
            }

            // Run Non-Maximum Suppression (NMS) to eliminate duplicate boxes
            val finalDetections = nms(rawDetections).take(maxResults).toMutableList()

            objectDetectorListener?.onResults(
                finalDetections,
                inferenceTime,
                rotatedHeight,
                rotatedWidth
            )
            return
        }

        if (objectDetector == null) {
            setupObjectDetector()
        }

        // Inference time is the difference between the system time at the start and finish of the
        // process
        var inferenceTime = SystemClock.uptimeMillis()

        // Create preprocessor for the image.
        // See https://www.tensorflow.org/lite/inference_with_metadata/
        //            lite_support#imageprocessor_architecture
        val imageProcessor =
            ImageProcessor.Builder()
                .add(Rot90Op(-imageRotation / 90))
                .build()

        // Preprocess the image and convert it into a TensorImage for detection.
        val tensorImage = imageProcessor.process(TensorImage.fromBitmap(image))

        val results = objectDetector?.detect(tensorImage)
        inferenceTime = SystemClock.uptimeMillis() - inferenceTime
        objectDetectorListener?.onResults(
            results,
            inferenceTime,
            tensorImage.height,
            tensorImage.width)
    }

    private fun nms(detections: List<Detection>): List<Detection> {
        val sorted = detections.sortedByDescending { it.categories.first().score }
        val selected = mutableListOf<Detection>()
        val active = BooleanArray(sorted.size) { true }
        
        for (i in sorted.indices) {
            if (!active[i]) continue
            val boxI = sorted[i]
            selected.add(boxI)
            for (j in i + 1 until sorted.size) {
                if (!active[j]) continue
                val boxJ = sorted[j]
                if (boxI.categories.first().label == boxJ.categories.first().label) {
                    val iou = calculateIoU(boxI.boundingBox, boxJ.boundingBox)
                    if (iou > 0.45f) {
                        active[j] = false
                    }
                }
            }
        }
        return selected
    }

    private fun calculateIoU(box1: RectF, box2: RectF): Float {
        val intersectionLeft = maxOf(box1.left, box2.left)
        val intersectionTop = maxOf(box1.top, box2.top)
        val intersectionRight = minOf(box1.right, box2.right)
        val intersectionBottom = minOf(box1.bottom, box2.bottom)
        
        val intersectionWidth = maxOf(0f, intersectionRight - intersectionLeft)
        val intersectionHeight = maxOf(0f, intersectionBottom - intersectionTop)
        val intersectionArea = intersectionWidth * intersectionHeight
        
        val area1 = (box1.right - box1.left) * (box1.bottom - box1.top)
        val area2 = (box2.right - box2.left) * (box2.bottom - box2.top)
        val unionArea = area1 + area2 - intersectionArea
        
        return if (unionArea > 0f) intersectionArea / unionArea else 0f
    }

    interface DetectorListener {
        fun onError(error: String)
        fun onResults(
          results: MutableList<Detection>?,
          inferenceTime: Long,
          imageHeight: Int,
          imageWidth: Int
        )
    }

    companion object {
        const val DELEGATE_CPU = 0
        const val DELEGATE_GPU = 1
        const val DELEGATE_NNAPI = 2
        
        const val MODEL_MOBILENETV1 = 0
        const val MODEL_EFFICIENTDETV0 = 1
        const val MODEL_EFFICIENTDETV1 = 2
        const val MODEL_EFFICIENTDETV2 = 3
        const val MODEL_YOLO11N = 4

        val COCO_LABELS = listOf(
            "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
            "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow",
            "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
            "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle",
            "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange", "broccoli",
            "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch", "potted plant", "bed", "dining table",
            "toilet", "tv", "laptop", "mouse", "remote", "keyboard", "cell phone", "microwave", "oven", "toaster",
            "sink", "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush"
        )
    }
}
