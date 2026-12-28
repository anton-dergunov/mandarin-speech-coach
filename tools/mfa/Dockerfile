# The Montreal Forced Aligner with its Mandarin model. See README.md.
# The image exists for Intel processors only; on Apple silicon it runs emulated.
FROM mmcauliffe/montreal-forced-aligner:v3.4.5@sha256:eb7e93e6933d77f38a47e6aa0385830822cac392e58680fc1b0319bda5d9e638

ADD --chmod=644 --checksum=sha256:c4c91c499ada0de35346481d4af69c7328075ddb0ce16a8cfb19fc74d0401199 \
    https://github.com/MontrealCorpusTools/mfa-models/releases/download/acoustic-mandarin_mfa-v3.0.0/mandarin_mfa.zip /mfa/
COPY --chmod=644 syllables.dict align.yaml /mfa/

ENTRYPOINT ["mfa"]
