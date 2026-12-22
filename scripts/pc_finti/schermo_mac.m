// Un secondo monitor finto per il Mac di prova. Resta attaccato finche' il programma e' aperto.
//   schermo_mac larghezza altezza x y retina(0/1)
#import <Cocoa/Cocoa.h>
@interface CGVirtualDisplayMode : NSObject
- (instancetype)initWithWidth:(unsigned)w height:(unsigned)h refreshRate:(double)r;
@end
@interface CGVirtualDisplaySettings : NSObject
@property unsigned hiDPI;
@property(retain) NSArray *modes;
@end
@interface CGVirtualDisplayDescriptor : NSObject
@property(retain) dispatch_queue_t queue;
@property(retain) NSString *name;
@property unsigned maxPixelsWide, maxPixelsHigh, productID, vendorID, serialNum;
@property CGSize sizeInMillimeters;
@end
@interface CGVirtualDisplay : NSObject
@property(readonly) unsigned displayID;
- (instancetype)initWithDescriptor:(CGVirtualDisplayDescriptor *)d;
- (BOOL)applySettings:(CGVirtualDisplaySettings *)s;
@end
int main(int n, char **a) {
    @autoreleasepool {
        unsigned w = atoi(a[1]), h = atoi(a[2]), k = atoi(a[5]) ? 2 : 1;
        CGVirtualDisplayDescriptor *d = [NSClassFromString(@"CGVirtualDisplayDescriptor") new];
        d.queue = dispatch_get_main_queue(); d.name = @"Monitor finto"; d.maxPixelsWide = w * k; d.maxPixelsHigh = h * k;
        d.sizeInMillimeters = CGSizeMake(520, 290); d.productID = 0x1234; d.vendorID = 0x3456; d.serialNum = k;
        CGVirtualDisplay *v = [[NSClassFromString(@"CGVirtualDisplay") alloc] initWithDescriptor:d];
        CGVirtualDisplaySettings *s = [NSClassFromString(@"CGVirtualDisplaySettings") new];
        s.hiDPI = k - 1;
        s.modes = @[ [[NSClassFromString(@"CGVirtualDisplayMode") alloc] initWithWidth:w height:h refreshRate:60] ];
        BOOL ok = v && [v applySettings:s];
        [NSThread sleepForTimeInterval:2];
        CGDisplayConfigRef c; CGBeginDisplayConfiguration(&c);
        CGConfigureDisplayMirrorOfDisplay(c, v.displayID, kCGNullDirectDisplay);
        CGConfigureDisplayOrigin(c, v.displayID, atoi(a[3]), atoi(a[4]));
        CGError e = CGCompleteDisplayConfiguration(c, kCGConfigureForSession);
        [NSThread sleepForTimeInterval:1];
        CGRect r = CGDisplayBounds(v.displayID);
        printf("ok=%d id=%u errore=%d zona=%.0f,%.0f,%.0f,%.0f\n", ok, v.displayID, e, r.origin.x, r.origin.y, r.size.width, r.size.height);
        fflush(stdout);
        dispatch_source_t fine = dispatch_source_create(DISPATCH_SOURCE_TYPE_READ, 0, 0, dispatch_get_main_queue());
        dispatch_source_set_event_handler(fine, ^{ (void)v; exit(0); });  // chiuso l'ingresso, il monitor si stacca
        dispatch_resume(fine);
        [[NSRunLoop mainRunLoop] run];
    }
}
