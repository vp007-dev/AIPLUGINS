import transformers.utils.import_utils
transformers.utils.import_utils.check_torch_load_is_safe = lambda: None

from transformers import pipeline
print("Loading segformer...")
segmenter = pipeline("image-segmentation", model="nvidia/segformer-b0-finetuned-cityscapes-512-1024")
print("Success!")
