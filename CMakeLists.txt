cmake_minimum_required(VERSION 3.20)
project(AeroSim VERSION 0.2.0 LANGUAGES CXX OBJCXX)

if(NOT APPLE)
    message(FATAL_ERROR "AeroSim's native AppKit UI must be built on macOS")
endif()

add_library(aerosim_flight_model STATIC src/flight_model.cpp)
target_include_directories(aerosim_flight_model PUBLIC native/include)
target_compile_features(aerosim_flight_model PUBLIC cxx_std_17)
set_target_properties(aerosim_flight_model PROPERTIES
    CXX_EXTENSIONS OFF
    POSITION_INDEPENDENT_CODE ON)

add_executable(AeroSim MACOSX_BUNDLE src/macos_app.mm)
set(AEROSIM_BUNDLE_NAME "AeroSim" CACHE STRING "Native application bundle name")
target_link_libraries(AeroSim PRIVATE aerosim_flight_model
    "-framework AppKit"
    "-framework UniformTypeIdentifiers")
target_compile_features(AeroSim PRIVATE cxx_std_17)
target_compile_options(AeroSim PRIVATE -fobjc-arc -Wall -Wextra -Wpedantic)
set_target_properties(AeroSim PROPERTIES
    OBJCXX_STANDARD 17
    OBJCXX_STANDARD_REQUIRED YES
    OUTPUT_NAME "${AEROSIM_BUNDLE_NAME}"
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/dist"
    MACOSX_BUNDLE_GUI_IDENTIFIER "dev.aerosim.flightlab"
    MACOSX_BUNDLE_BUNDLE_NAME "AeroSim"
    MACOSX_BUNDLE_SHORT_VERSION_STRING "0.2.0"
    MACOSX_BUNDLE_LONG_VERSION_STRING "0.2.0"
    MACOSX_BUNDLE_INFO_PLIST "${CMAKE_CURRENT_SOURCE_DIR}/macos/Info.plist")
