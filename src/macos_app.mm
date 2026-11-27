#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>

#include "aerosim/flight_model.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <string>
#include <vector>

namespace {
NSColor* RGB(CGFloat r, CGFloat g, CGFloat b) {
    return [NSColor colorWithRed:r / 255.0 green:g / 255.0 blue:b / 255.0 alpha:1.0];
}
NSColor* Ink() { return RGB(25, 42, 62); }
NSColor* Muted() { return RGB(111, 126, 143); }
NSColor* Blue() { return RGB(42, 111, 219); }
NSColor* Canvas() { return RGB(242, 246, 250); }
NSColor* Line() { return RGB(221, 228, 236); }

NSTextField* Label(NSString* text, CGFloat size, NSColor* color, NSFontWeight weight = NSFontWeightRegular) {
    NSTextField* field = [NSTextField labelWithString:text];
    field.font = [NSFont systemFontOfSize:size weight:weight];
    field.textColor = color;
    return field;
}
void AddSubview(NSView* parent, NSView* child) {
    child.translatesAutoresizingMaskIntoConstraints = NO;
    [parent addSubview:child];
}
void StyleCard(NSView* view, NSColor* color = nil) {
    if (!color) color = [NSColor whiteColor];
    view.wantsLayer = YES;
    view.layer.backgroundColor = color.CGColor;
    view.layer.cornerRadius = 14.0;
    view.layer.borderWidth = 1.0;
    view.layer.borderColor = Line().CGColor;
}
NSString* Format(NSString* format, double value) {
    return [NSString stringWithFormat:format, value];
}
}  // namespace

@interface FlightChartView : NSView {
@private
    std::vector<aerosim::FlightPoint> points_;
}
- (void)setProfile:(const std::vector<aerosim::FlightPoint>&)points;
@end

@implementation FlightChartView
- (void)setProfile:(const std::vector<aerosim::FlightPoint>&)points {
    points_ = points;
    [self setNeedsDisplay:YES];
}
- (BOOL)isFlipped { return YES; }
- (void)drawRect:(NSRect)dirtyRect {
    [[NSColor whiteColor] setFill];
    NSRectFill(self.bounds);
    NSDictionary* titleStyle = @{NSFontAttributeName:[NSFont systemFontOfSize:13 weight:NSFontWeightSemibold], NSForegroundColorAttributeName:Ink()};
    [@"FLIGHT PROFILE" drawAtPoint:NSMakePoint(22, 18) withAttributes:titleStyle];
    NSDictionary* unitStyle = @{NSFontAttributeName:[NSFont systemFontOfSize:11], NSForegroundColorAttributeName:Muted()};
    [@"ALTITUDE · m" drawAtPoint:NSMakePoint(22, 43) withAttributes:unitStyle];

    const CGFloat left = 62.0, right = 22.0, top = 72.0, bottom = 46.0;
    NSRect plot = NSMakeRect(left, top, std::max(1.0, NSWidth(self.bounds) - left - right), std::max(1.0, NSHeight(self.bounds) - top - bottom));
    [Line() setStroke];
    for (int i = 0; i <= 4; ++i) {
        CGFloat y = NSMinY(plot) + NSHeight(plot) * i / 4.0;
        NSBezierPath* line = [NSBezierPath bezierPath];
        [line moveToPoint:NSMakePoint(NSMinX(plot), y)];
        [line lineToPoint:NSMakePoint(NSMaxX(plot), y)];
        [line stroke];
    }
    if (points_.empty()) {
        NSDictionary* emptyStyle = @{NSFontAttributeName:[NSFont systemFontOfSize:14], NSForegroundColorAttributeName:Muted()};
        [@"Run a flight to see its trajectory" drawAtPoint:NSMakePoint(NSMinX(plot) + 18, NSMidY(plot)) withAttributes:emptyStyle];
        return;
    }
    double maxDistance = 1.0, maxAltitude = 1.0;
    for (const auto& point : points_) {
        maxDistance = std::max(maxDistance, point.distance_m);
        maxAltitude = std::max(maxAltitude, point.altitude_m);
    }
    NSBezierPath* curve = [NSBezierPath bezierPath];
    curve.lineWidth = 3.0;
    for (size_t i = 0; i < points_.size(); ++i) {
        const auto& point = points_[i];
        CGFloat x = NSMinX(plot) + (point.distance_m / maxDistance) * NSWidth(plot);
        CGFloat y = NSMaxY(plot) - (point.altitude_m / maxAltitude) * NSHeight(plot);
        if (i == 0) [curve moveToPoint:NSMakePoint(x, y)];
        else [curve lineToPoint:NSMakePoint(x, y)];
    }
    [Blue() setStroke];
    [curve stroke];
    NSDictionary* xStyle = @{NSFontAttributeName:[NSFont systemFontOfSize:11], NSForegroundColorAttributeName:Muted()};
    [Format(@"%.0f m", maxDistance) drawAtPoint:NSMakePoint(NSMaxX(plot) - 34, NSMaxY(plot) + 12) withAttributes:xStyle];
    [@"DISTANCE · m" drawAtPoint:NSMakePoint(NSMidX(plot) - 36, NSMaxY(plot) + 12) withAttributes:xStyle];
}
@end

@interface DesignCanvasView : NSView {
@private
    std::vector<std::array<double, 2>>* outline_;
    size_t dragging_;
    void (^onChange_)(double, double);
}
- (instancetype)initWithOutline:(std::vector<std::array<double, 2>>*)outline changed:(void (^)(double, double))changed;
@end

@implementation DesignCanvasView
- (instancetype)initWithOutline:(std::vector<std::array<double, 2>>*)outline changed:(void (^)(double, double))changed {
    self = [super initWithFrame:NSZeroRect];
    if (self) { outline_ = outline; dragging_ = SIZE_MAX; onChange_ = [changed copy]; }
    return self;
}
- (BOOL)isFlipped { return YES; }
- (NSPoint)screenPointFor:(const std::array<double, 2>&)point {
    return NSMakePoint(NSMidX(self.bounds) + point[0] * 1.7, NSMidY(self.bounds) - point[1] * 1.7);
}
- (void)drawRect:(NSRect)dirtyRect {
    [[NSColor whiteColor] setFill]; NSRectFill(self.bounds);
    [Line() setStroke];
    for (CGFloat x = 18; x < NSWidth(self.bounds); x += 28) {
        NSBezierPath* grid = [NSBezierPath bezierPath]; [grid moveToPoint:NSMakePoint(x, 14)]; [grid lineToPoint:NSMakePoint(x, NSHeight(self.bounds) - 14)]; [grid stroke];
    }
    for (CGFloat y = 14; y < NSHeight(self.bounds); y += 28) {
        NSBezierPath* grid = [NSBezierPath bezierPath]; [grid moveToPoint:NSMakePoint(14, y)]; [grid lineToPoint:NSMakePoint(NSWidth(self.bounds) - 14, y)]; [grid stroke];
    }
    if (!outline_ || outline_->size() < 3) return;
    NSBezierPath* wing = [NSBezierPath bezierPath];
    [wing moveToPoint:[self screenPointFor:outline_->front()]];
    for (size_t i = 1; i < outline_->size(); ++i) [wing lineToPoint:[self screenPointFor:(*outline_)[i]]];
    [wing closePath];
    [[RGB(230, 240, 252) colorWithAlphaComponent:0.9] setFill]; [wing fill];
    [Blue() setStroke]; wing.lineWidth = 2.0; [wing stroke];
    for (const auto& point : *outline_) {
        NSPoint center = [self screenPointFor:point];
        NSRect dot = NSMakeRect(center.x - 5, center.y - 5, 10, 10);
        [Blue() setFill]; [[NSBezierPath bezierPathWithOvalInRect:dot] fill];
    }
}
- (void)mouseDown:(NSEvent*)event {
    if (!outline_) return;
    NSPoint point = [self convertPoint:event.locationInWindow fromView:nil];
    CGFloat nearest = 18.0;
    dragging_ = SIZE_MAX;
    for (size_t i = 0; i < outline_->size(); ++i) {
        NSPoint p = [self screenPointFor:(*outline_)[i]];
        CGFloat distance = hypot(point.x - p.x, point.y - p.y);
        if (distance < nearest) { nearest = distance; dragging_ = i; }
    }
}
- (void)mouseDragged:(NSEvent*)event {
    if (dragging_ == SIZE_MAX || !outline_) return;
    NSPoint point = [self convertPoint:event.locationInWindow fromView:nil];
    (*outline_)[dragging_][0] = std::clamp((point.x - NSMidX(self.bounds)) / 1.7, -140.0, 140.0);
    (*outline_)[dragging_][1] = std::clamp((NSMidY(self.bounds) - point.y) / 1.7, -140.0, 140.0);
    double minX = (*outline_)[0][0], maxX = minX, area = 0.0;
    for (size_t i = 0; i < outline_->size(); ++i) {
        const auto& a = (*outline_)[i]; const auto& b = (*outline_)[(i + 1) % outline_->size()];
        minX = std::min(minX, a[0]); maxX = std::max(maxX, a[0]);
        area += a[0] * b[1] - b[0] * a[1];
    }
    if (onChange_) onChange_(std::max(0.05, (maxX - minX) / 1000.0), std::max(0.001, std::abs(area) / 2000000.0));
    [self setNeedsDisplay:YES];
}
- (void)mouseUp:(NSEvent*)event { dragging_ = SIZE_MAX; }
@end

@interface AeroAppController : NSObject <NSApplicationDelegate> {
@private
    NSWindow* window_;
    NSTextField* inputs_[6];
    NSTextField* statValues_[3];
    NSTextField* status_;
    FlightChartView* chart_;
    DesignCanvasView* design_;
    aerosim::AircraftParameters aircraft_;
    aerosim::Environment environment_;
    aerosim::FlightResult latest_;
    std::vector<std::array<double, 2>> outline_;
    std::vector<double> distances_;
    std::vector<double> heights_;
    uint64_t seed_;
}
- (void)runFlight:(id)sender;
- (void)saveDesign:(id)sender;
- (void)loadDesign:(id)sender;
- (void)resetResults:(id)sender;
@end

@implementation AeroAppController
- (instancetype)init {
    self = [super init];
    if (self) {
        outline_ = {{{-50, 0}}, {{0, -70}}, {{50, 0}}, {{0, 25}}};
        aircraft_.area_m2 = 0.009;
        aircraft_.span_m = 0.14;
        aircraft_.aspect_ratio = 2.2;
        aircraft_.mass_kg = 0.016;
        aircraft_.launch_speed_mps = 8.0;
        aircraft_.launch_angle_degrees = 12.0;
        environment_.temperature_c = 20.0;
        environment_.pressure_hpa = 1013.25;
        environment_.wind_speed_mps = 5.0;
        seed_ = 1;
    }
    return self;
}
- (void)applicationDidFinishLaunching:(NSNotification*)notification {
    [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    NSRect frame = NSMakeRect(0, 0, 1320, 860);
    window_ = [[NSWindow alloc] initWithContentRect:frame styleMask:(NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable) backing:NSBackingStoreBuffered defer:NO];
    window_.title = @"AeroSim";
    window_.minSize = NSMakeSize(1000, 720);
    [window_ center];
    NSView* root = [[NSView alloc] initWithFrame:frame];
    root.wantsLayer = YES; root.layer.backgroundColor = Canvas().CGColor;
    window_.contentView = root;

    NSView* header = [[NSView alloc] init];
    header.wantsLayer = YES; header.layer.backgroundColor = Ink().CGColor;
    AddSubview(root, header);
    NSTextField* title = Label(@"AeroSim", 25, [NSColor whiteColor], NSFontWeightBold);
    NSTextField* subtitle = Label(@"PAPER AIRCRAFT FLIGHT LAB", 10, RGB(188, 205, 222), NSFontWeightSemibold);
    NSTextField* badge = Label(@"NATIVE C++ ENGINE", 10, RGB(188, 205, 222), NSFontWeightSemibold);
    AddSubview(header, title); AddSubview(header, subtitle); AddSubview(header, badge);
    [NSLayoutConstraint activateConstraints:@[
        [header.topAnchor constraintEqualToAnchor:root.topAnchor], [header.leadingAnchor constraintEqualToAnchor:root.leadingAnchor], [header.trailingAnchor constraintEqualToAnchor:root.trailingAnchor], [header.heightAnchor constraintEqualToConstant:76],
        [title.leadingAnchor constraintEqualToAnchor:header.leadingAnchor constant:28], [title.centerYAnchor constraintEqualToAnchor:header.centerYAnchor constant:-8],
        [subtitle.leadingAnchor constraintEqualToAnchor:title.trailingAnchor constant:18], [subtitle.centerYAnchor constraintEqualToAnchor:title.centerYAnchor constant:3],
        [badge.trailingAnchor constraintEqualToAnchor:header.trailingAnchor constant:-30], [badge.centerYAnchor constraintEqualToAnchor:header.centerYAnchor]
    ]];

    NSView* sidebar = [[NSView alloc] init]; StyleCard(sidebar);
    NSView* main = [[NSView alloc] init];
    AddSubview(root, sidebar); AddSubview(root, main);
    [NSLayoutConstraint activateConstraints:@[
        [sidebar.topAnchor constraintEqualToAnchor:header.bottomAnchor constant:22], [sidebar.leadingAnchor constraintEqualToAnchor:root.leadingAnchor constant:24], [sidebar.bottomAnchor constraintEqualToAnchor:root.bottomAnchor constant:-24], [sidebar.widthAnchor constraintEqualToConstant:292],
        [main.topAnchor constraintEqualToAnchor:sidebar.topAnchor], [main.leadingAnchor constraintEqualToAnchor:sidebar.trailingAnchor constant:20], [main.trailingAnchor constraintEqualToAnchor:root.trailingAnchor constant:-24], [main.bottomAnchor constraintEqualToAnchor:sidebar.bottomAnchor]
    ]];
    NSTextField* setupTitle = Label(@"Flight setup", 18, Ink(), NSFontWeightBold);
    NSTextField* setupHint = Label(@"Tune launch and weather", 12, Muted());
    AddSubview(sidebar, setupTitle); AddSubview(sidebar, setupHint);
    [NSLayoutConstraint activateConstraints:@[
        [setupTitle.topAnchor constraintEqualToAnchor:sidebar.topAnchor constant:22], [setupTitle.leadingAnchor constraintEqualToAnchor:sidebar.leadingAnchor constant:20],
        [setupHint.topAnchor constraintEqualToAnchor:setupTitle.bottomAnchor constant:4], [setupHint.leadingAnchor constraintEqualToAnchor:setupTitle.leadingAnchor]
    ]];
    NSArray<NSString*>* names = @[@"Paper mass", @"Launch speed", @"Launch angle", @"Temperature", @"Pressure", @"Wind speed"];
    NSArray<NSString*>* units = @[@"kg", @"m/s", @"°", @"°C", @"hPa", @"m/s"];
    NSArray<NSString*>* values = @[@"0.016", @"8.0", @"12", @"20", @"1013.25", @"5"];
    NSView* previous = setupHint;
    for (NSInteger i = 0; i < 6; ++i) {
        NSTextField* name = Label(names[i], 12, Ink(), NSFontWeightMedium);
        NSTextField* unit = Label(units[i], 11, Muted());
        NSTextField* input = [NSTextField textFieldWithString:values[i]];
        input.font = [NSFont systemFontOfSize:13]; input.alignment = NSTextAlignmentRight;
        input.bezelStyle = NSTextFieldRoundedBezel; inputs_[i] = input;
        AddSubview(sidebar, name); AddSubview(sidebar, input); AddSubview(sidebar, unit);
        [NSLayoutConstraint activateConstraints:@[
            [name.topAnchor constraintEqualToAnchor:previous.bottomAnchor constant:18], [name.leadingAnchor constraintEqualToAnchor:sidebar.leadingAnchor constant:20], [name.widthAnchor constraintEqualToConstant:100],
            [input.centerYAnchor constraintEqualToAnchor:name.centerYAnchor], [input.trailingAnchor constraintEqualToAnchor:sidebar.trailingAnchor constant:-49], [input.widthAnchor constraintEqualToConstant:86],
            [unit.leadingAnchor constraintEqualToAnchor:input.trailingAnchor constant:7], [unit.centerYAnchor constraintEqualToAnchor:name.centerYAnchor]
        ]];
        previous = name;
    }
    NSButton* run = [NSButton buttonWithTitle:@"Run flight" target:self action:@selector(runFlight:)];
    run.tag = 1; run.bezelStyle = NSBezelStyleRounded; run.keyEquivalent = @"\r";
    run.wantsLayer = YES; run.layer.backgroundColor = Blue().CGColor; run.contentTintColor = [NSColor whiteColor];
    NSButton* multi = [NSButton buttonWithTitle:@"Run 10 flights" target:self action:@selector(runFlight:)]; multi.tag = 10; multi.bezelStyle = NSBezelStyleRounded;
    NSButton* save = [NSButton buttonWithTitle:@"Save aircraft JSON…" target:self action:@selector(saveDesign:)]; save.bezelStyle = NSBezelStyleRounded;
    NSButton* load = [NSButton buttonWithTitle:@"Load aircraft JSON…" target:self action:@selector(loadDesign:)]; load.bezelStyle = NSBezelStyleRounded;
    NSButton* reset = [NSButton buttonWithTitle:@"Clear results" target:self action:@selector(resetResults:)]; reset.bezelStyle = NSBezelStyleRounded;
    NSArray* buttons = @[run, multi, save, load, reset];
    previous = inputs_[5];
    for (NSButton* button in buttons) {
        AddSubview(sidebar, button);
        [NSLayoutConstraint activateConstraints:@[[button.topAnchor constraintEqualToAnchor:previous.bottomAnchor constant:14], [button.leadingAnchor constraintEqualToAnchor:sidebar.leadingAnchor constant:20], [button.trailingAnchor constraintEqualToAnchor:sidebar.trailingAnchor constant:-20], [button.heightAnchor constraintEqualToConstant:34]]];
        previous = button;
    }
    status_ = Label(@"Ready for launch", 11, Muted());
    AddSubview(sidebar, status_);
    [NSLayoutConstraint activateConstraints:@[[status_.topAnchor constraintEqualToAnchor:previous.bottomAnchor constant:12], [status_.leadingAnchor constraintEqualToAnchor:sidebar.leadingAnchor constant:20], [status_.trailingAnchor constraintEqualToAnchor:sidebar.trailingAnchor constant:-20]]];

    NSStackView* stats = [[NSStackView alloc] init]; stats.orientation = NSUserInterfaceLayoutOrientationHorizontal; stats.distribution = NSStackViewDistributionFillEqually; stats.spacing = 12;
    AddSubview(main, stats);
    NSArray* statNames = @[@"DISTANCE", @"PEAK HEIGHT", @"FLIGHT TIME"];
    for (NSInteger i = 0; i < 3; ++i) {
        NSView* card = [[NSView alloc] init]; StyleCard(card); [stats addArrangedSubview:card];
        NSTextField* key = Label(statNames[i], 10, Muted(), NSFontWeightSemibold);
        statValues_[i] = Label(@"—", 23, Ink(), NSFontWeightBold);
        AddSubview(card, key); AddSubview(card, statValues_[i]);
        [NSLayoutConstraint activateConstraints:@[[key.topAnchor constraintEqualToAnchor:card.topAnchor constant:14], [key.leadingAnchor constraintEqualToAnchor:card.leadingAnchor constant:16], [statValues_[i].topAnchor constraintEqualToAnchor:key.bottomAnchor constant:5], [statValues_[i].leadingAnchor constraintEqualToAnchor:key.leadingAnchor]]];
    }
    NSView* chartCard = [[NSView alloc] init]; StyleCard(chartCard); AddSubview(main, chartCard);
    chart_ = [[FlightChartView alloc] init]; AddSubview(chartCard, chart_);
    NSView* designCard = [[NSView alloc] init]; StyleCard(designCard); AddSubview(main, designCard);
    NSTextField* designTitle = Label(@"Aircraft outline", 15, Ink(), NSFontWeightSemibold);
    NSTextField* designHint = Label(@"Drag a blue point to reshape the wing", 11, Muted());
    AddSubview(designCard, designTitle); AddSubview(designCard, designHint);
    design_ = [[DesignCanvasView alloc] initWithOutline:&outline_ changed:^(double span, double area) {
        aircraft_.span_m = span; aircraft_.area_m2 = area;
        aircraft_.aspect_ratio = area > 0 ? span * span / area : 1.0;
        status_.stringValue = [NSString stringWithFormat:@"Outline updated · %.2f m span · %.3f m²", span, area];
    }];
    AddSubview(designCard, design_);
    [NSLayoutConstraint activateConstraints:@[
        [stats.topAnchor constraintEqualToAnchor:main.topAnchor], [stats.leadingAnchor constraintEqualToAnchor:main.leadingAnchor], [stats.trailingAnchor constraintEqualToAnchor:main.trailingAnchor], [stats.heightAnchor constraintEqualToConstant:88],
        [chartCard.topAnchor constraintEqualToAnchor:stats.bottomAnchor constant:14], [chartCard.leadingAnchor constraintEqualToAnchor:main.leadingAnchor], [chartCard.trailingAnchor constraintEqualToAnchor:main.trailingAnchor], [chartCard.heightAnchor constraintGreaterThanOrEqualToConstant:360],
        [designCard.topAnchor constraintEqualToAnchor:chartCard.bottomAnchor constant:14], [designCard.leadingAnchor constraintEqualToAnchor:main.leadingAnchor], [designCard.trailingAnchor constraintEqualToAnchor:main.trailingAnchor], [designCard.bottomAnchor constraintEqualToAnchor:main.bottomAnchor], [designCard.heightAnchor constraintGreaterThanOrEqualToConstant:200],
        [chart_.topAnchor constraintEqualToAnchor:chartCard.topAnchor], [chart_.leadingAnchor constraintEqualToAnchor:chartCard.leadingAnchor], [chart_.trailingAnchor constraintEqualToAnchor:chartCard.trailingAnchor], [chart_.bottomAnchor constraintEqualToAnchor:chartCard.bottomAnchor],
        [designTitle.topAnchor constraintEqualToAnchor:designCard.topAnchor constant:14], [designTitle.leadingAnchor constraintEqualToAnchor:designCard.leadingAnchor constant:16],
        [designHint.leadingAnchor constraintEqualToAnchor:designTitle.trailingAnchor constant:12], [designHint.centerYAnchor constraintEqualToAnchor:designTitle.centerYAnchor],
        [design_.topAnchor constraintEqualToAnchor:designTitle.bottomAnchor constant:10], [design_.leadingAnchor constraintEqualToAnchor:designCard.leadingAnchor constant:12], [design_.trailingAnchor constraintEqualToAnchor:designCard.trailingAnchor constant:-12], [design_.bottomAnchor constraintEqualToAnchor:designCard.bottomAnchor constant:-12]
    ]];
    NSMenu* mainMenu = [[NSMenu alloc] init];
    NSMenuItem* appMenuItem = [[NSMenuItem alloc] init]; [mainMenu addItem:appMenuItem];
    NSMenu* appMenu = [[NSMenu alloc] initWithTitle:@"AeroSim"];
    [appMenu addItemWithTitle:@"Quit AeroSim" action:@selector(terminate:) keyEquivalent:@"q"];
    appMenuItem.submenu = appMenu; NSApp.mainMenu = mainMenu;
    [window_ makeKeyAndOrderFront:nil]; [NSApp activateIgnoringOtherApps:YES];
}
- (void)readInputs {
    aircraft_.mass_kg = inputs_[0].doubleValue;
    aircraft_.launch_speed_mps = inputs_[1].doubleValue;
    aircraft_.launch_angle_degrees = inputs_[2].doubleValue;
    environment_.temperature_c = inputs_[3].doubleValue;
    environment_.pressure_hpa = inputs_[4].doubleValue;
    environment_.wind_speed_mps = inputs_[5].doubleValue;
}
- (void)runFlight:(id)sender {
    [self readInputs];
    const NSInteger count = std::max<NSInteger>(1, ((NSButton*)sender).tag);
    try {
        distances_.clear(); heights_.clear();
        for (NSInteger i = 0; i < count; ++i) {
            latest_ = aerosim::simulate_flight(aircraft_, environment_, 1.0, seed_++);
            distances_.push_back(latest_.distance_m); heights_.push_back(latest_.max_height_m);
        }
        [chart_ setProfile:latest_.profile];
        auto mean = [](const std::vector<double>& values) { return std::accumulate(values.begin(), values.end(), 0.0) / std::max<size_t>(1, values.size()); };
        auto deviation = [&](const std::vector<double>& values) {
            double avg = mean(values), sum = 0; for (double v : values) sum += (v - avg) * (v - avg);
            return std::sqrt(sum / std::max<size_t>(1, values.size()));
        };
        statValues_[0].stringValue = count > 1 ? [NSString stringWithFormat:@"%.1f ± %.1f m", mean(distances_), deviation(distances_)] : Format(@"%.1f m", latest_.distance_m);
        statValues_[1].stringValue = count > 1 ? [NSString stringWithFormat:@"%.1f ± %.1f m", mean(heights_), deviation(heights_)] : Format(@"%.1f m", latest_.max_height_m);
        statValues_[2].stringValue = Format(@"%.2f s", latest_.flight_time_s);
        status_.stringValue = [NSString stringWithFormat:@"Completed %ld flight%@", (long)count, count == 1 ? @"" : @"s"];
    } catch (const std::exception& error) {
        status_.stringValue = [NSString stringWithUTF8String:error.what()];
    }
}
- (void)resetResults:(id)sender {
    distances_.clear(); heights_.clear(); latest_ = {};
    [chart_ setProfile:latest_.profile];
    for (NSInteger i = 0; i < 3; ++i) statValues_[i].stringValue = @"—";
    status_.stringValue = @"Results cleared";
}
- (void)saveDesign:(id)sender {
    NSSavePanel* panel = [NSSavePanel savePanel]; panel.allowedContentTypes = @[[UTType typeWithFilenameExtension:@"json"]]; panel.nameFieldStringValue = @"aircraft-design.json";
    if ([panel runModal] != NSModalResponseOK) return;
    NSMutableArray* points = [NSMutableArray array];
    for (const auto& point : outline_) [points addObject:@[@(point[0]), @(point[1])]];
    NSDictionary* document = @{@"formatVersion":@1, @"name":@"Custom aircraft", @"outline":points,
        @"aircraft":@{@"massKg":@(aircraft_.mass_kg), @"areaM2":@(aircraft_.area_m2), @"spanM":@(aircraft_.span_m), @"aspectRatio":@(aircraft_.aspect_ratio), @"liftCoefficient":@(aircraft_.lift_coefficient), @"dragCoefficient":@(aircraft_.drag_coefficient), @"launchSpeedMps":@(aircraft_.launch_speed_mps), @"launchAngleDegrees":@(aircraft_.launch_angle_degrees)}};
    NSError* error = nil;
    NSData* data = [NSJSONSerialization dataWithJSONObject:document options:NSJSONWritingPrettyPrinted error:&error];
    if (!data) {
        status_.stringValue = error ? [NSString stringWithFormat:@"Could not encode aircraft design: %@", error.localizedDescription] : @"Could not encode aircraft design";
        return;
    }
    if (![data writeToURL:panel.URL atomically:YES]) {
        status_.stringValue = @"Could not write aircraft design file";
        return;
    }
    status_.stringValue = @"Aircraft design saved";
}
- (void)loadDesign:(id)sender {
    NSOpenPanel* panel = [NSOpenPanel openPanel]; panel.allowedContentTypes = @[[UTType typeWithFilenameExtension:@"json"]];
    if ([panel runModal] != NSModalResponseOK) return;
    NSData* data = [NSData dataWithContentsOfURL:panel.URL];
    if (!data) { status_.stringValue = @"Could not read that design file"; return; }
    NSError* error = nil;
    id document = [NSJSONSerialization JSONObjectWithData:data options:NSJSONReadingMutableContainers error:&error];
    if (error || !([document isKindOfClass:[NSDictionary class]] || [document isKindOfClass:[NSArray class]])) { status_.stringValue = @"Could not read that design file"; return; }
    NSArray* points = [document isKindOfClass:[NSArray class]] ? document : document[@"outline"];
    BOOL legacy3D = NO;
    if (![points isKindOfClass:[NSArray class]] && [document isKindOfClass:[NSDictionary class]]) {
        points = document[@"points"];
        legacy3D = YES;
    }
    if ([points isKindOfClass:[NSArray class]] && points.count >= 3) {
        outline_.clear();
        for (NSArray* pair in points) {
            if (![pair isKindOfClass:[NSArray class]] || pair.count < 2) continue;
            const double x = [pair[0] doubleValue];
            const double y = legacy3D && pair.count > 2 ? [pair[2] doubleValue] : [pair[1] doubleValue];
            outline_.push_back({x, y});
        }
        if (outline_.size() > 3 && outline_.front() == outline_.back()) outline_.pop_back();
        double extent = 0.0;
        for (const auto& point : outline_) extent = std::max(extent, std::max(std::abs(point[0]), std::abs(point[1])));
        if (extent > 140.0) {
            const double scale = 100.0 / extent;
            for (auto& point : outline_) { point[0] *= scale; point[1] *= scale; }
        }
    }
    NSDictionary* p = [document isKindOfClass:[NSDictionary class]] ? document[@"aircraft"] : nil;
    if (outline_.size() >= 3 && ![p isKindOfClass:[NSDictionary class]]) {
        double minX = outline_.front()[0], maxX = minX, signedArea = 0.0;
        for (size_t i = 0; i < outline_.size(); ++i) {
            const auto& a = outline_[i]; const auto& b = outline_[(i + 1) % outline_.size()];
            minX = std::min(minX, a[0]); maxX = std::max(maxX, a[0]);
            signedArea += a[0] * b[1] - b[0] * a[1];
        }
        aircraft_.span_m = std::max(0.05, (maxX - minX) / 1000.0);
        aircraft_.area_m2 = std::max(0.001, std::abs(signedArea) / 2000000.0);
        aircraft_.aspect_ratio = aircraft_.span_m * aircraft_.span_m / aircraft_.area_m2;
    }
    if ([p isKindOfClass:[NSDictionary class]]) {
        auto read = [p](NSString* key, double& value) { id candidate = p[key]; if ([candidate respondsToSelector:@selector(doubleValue)]) value = [candidate doubleValue]; };
        read(@"massKg", aircraft_.mass_kg); read(@"areaM2", aircraft_.area_m2); read(@"spanM", aircraft_.span_m);
        read(@"aspectRatio", aircraft_.aspect_ratio); read(@"liftCoefficient", aircraft_.lift_coefficient);
        read(@"dragCoefficient", aircraft_.drag_coefficient); read(@"launchSpeedMps", aircraft_.launch_speed_mps);
        read(@"launchAngleDegrees", aircraft_.launch_angle_degrees);
        inputs_[0].doubleValue = aircraft_.mass_kg; inputs_[1].doubleValue = aircraft_.launch_speed_mps; inputs_[2].doubleValue = aircraft_.launch_angle_degrees;
    }
    [design_ setNeedsDisplay:YES]; status_.stringValue = @"Aircraft design loaded";
}
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication*)sender { return YES; }
@end

int main(int argc, const char* argv[]) {
    (void)argc;
    (void)argv;
    @autoreleasepool {
        NSApplication* app = [NSApplication sharedApplication];
        AeroAppController* delegate = [[AeroAppController alloc] init];
        app.delegate = delegate;
        [app run];
    }
    return 0;
}
