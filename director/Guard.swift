import AVFoundation
import Vision
import Foundation

struct Sample: Codable {
    let t: Double
    let mouth: Double
    let faces, text, animals, focus: [[Double]]
}
func boxes(_ observations: [VNDetectedObjectObservation]) -> [[Double]] {
    observations.map { o in
        let b = o.boundingBox
        return [Double(b.minX),Double(1-b.maxY),Double(b.width),Double(b.height)]
    }
}
let args = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: args[1]))
let reader = AVAssetImageGenerator(asset: asset)
reader.appliesPreferredTrackTransform = true
reader.maximumSize = CGSize(width: 960, height: 960)
reader.requestedTimeToleranceBefore = .zero
reader.requestedTimeToleranceAfter = CMTime(seconds:0.05,preferredTimescale:600)
var results = [Sample]()
for t in stride(from:0.0,to:asset.duration.seconds,by: args.count > 3 ? 1.0 : 0.4) {
    autoreleasepool {
        do {
            let image = try reader.copyCGImage(at: CMTime(seconds:t,preferredTimescale:600), actualTime:nil)
            let face = VNDetectFaceLandmarksRequest()
            let text = VNRecognizeTextRequest()
            text.recognitionLevel = .accurate
            text.recognitionLanguages = ["ko-KR","en-US"]
            text.usesLanguageCorrection = false
            try VNImageRequestHandler(cgImage:image).perform(args.count > 3 ? [face] : [face,text])
            let animals = VNRecognizeAnimalsRequest()
            let focus = VNGenerateAttentionBasedSaliencyImageRequest()
            do {
                try VNImageRequestHandler(cgImage:image).perform([animals,focus])
            } catch { fputs("Subject detection unavailable\n",stderr) }
            let mouths = (face.results ?? []).compactMap { f -> Double? in
                guard let lips = f.landmarks?.innerLips else {return nil}
                let points = lips.normalizedPoints.map { Double($0.y) }
                return (points.max() ?? 0) - (points.min() ?? 0)
            }
            let pets = (animals.results ?? []).filter { ($0.labels.first?.confidence ?? 0) >= 0.45 }
            let subjects = focus.results?.first?.salientObjects ?? []
            results.append(Sample(t:t,mouth:mouths.max() ?? 0,faces:boxes(face.results ?? []),text:boxes(text.results ?? []),animals:boxes(pets),focus:boxes(subjects)))
            if results.count % 100 == 0 { fputs("Samples \(results.count)\n",stderr) }
        } catch {
            fputs("Vision sample unavailable\n",stderr)
        }
    }
}
try JSONEncoder().encode(results).write(to: URL(fileURLWithPath:args[2]),options:.atomic)
